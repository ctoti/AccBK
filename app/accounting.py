from collections import defaultdict
from datetime import date
from decimal import Decimal
from io import BytesIO, StringIO

from flask import make_response
from openpyxl import Workbook

from app import db
from app.audit import log_action
from app.models import Account, Transaction, TransactionLine


POSTED = "posted"


def money(value):
    return Decimal(str(value or 0)).quantize(Decimal("0.01"))


def parse_date(value, default=None):
    if not value:
        return default or date.today()
    if isinstance(value, date):
        return value
    return date.fromisoformat(value)


def validate_balanced(lines):
    if len(lines) < 2:
        raise ValueError("A transaction must affect at least two accounts.")
    total_debit = sum(money(line.get("debit")) for line in lines)
    total_credit = sum(money(line.get("credit")) for line in lines)
    if total_debit <= 0 or total_credit <= 0:
        raise ValueError("Debit and credit totals must be greater than zero.")
    if total_debit != total_credit:
        raise ValueError("Total debits must equal total credits.")


def create_transaction(date_value, reference, description, transaction_type, lines, user_id=None, status="posted", source_type=None, source_id=None, tax_component=0):
    validate_balanced(lines)
    transaction = Transaction(
        date=parse_date(date_value),
        reference=reference,
        description=description,
        transaction_type=transaction_type,
        status=status,
        source_type=source_type,
        source_id=source_id,
        created_by_id=user_id,
        tax_component=money(tax_component),
    )
    for line in lines:
        transaction.lines.append(
            TransactionLine(
                account_id=int(line["account_id"]),
                debit=money(line.get("debit")),
                credit=money(line.get("credit")),
                memo=line.get("memo"),
            )
        )
    db.session.add(transaction)
    db.session.flush()
    log_action("create", "Transaction", transaction.id, reference)
    return transaction


def post_transaction(transaction, approver_id=None):
    validate_balanced([{"debit": line.debit, "credit": line.credit, "account_id": line.account_id} for line in transaction.lines])
    transaction.status = POSTED
    transaction.approved_by_id = approver_id
    log_action("post", "Transaction", transaction.id, transaction.reference)


def account_balances(start=None, end=None, account_ids=None):
    query = (
        db.session.query(TransactionLine, Account, Transaction)
        .join(Account, TransactionLine.account_id == Account.id)
        .join(Transaction, TransactionLine.transaction_id == Transaction.id)
        .filter(Transaction.status == POSTED, Transaction.is_deleted.is_(False))
    )
    if start:
        query = query.filter(Transaction.date >= parse_date(start))
    if end:
        query = query.filter(Transaction.date <= parse_date(end))
    if account_ids:
        query = query.filter(Account.id.in_(account_ids))

    balances = defaultdict(lambda: {"debit": Decimal("0.00"), "credit": Decimal("0.00"), "net": Decimal("0.00")})
    for line, account, transaction in query.order_by(Transaction.date, Transaction.reference).all():
        row = balances[account.id]
        row["account"] = account
        row["debit"] += money(line.debit)
        row["credit"] += money(line.credit)
        row["net"] += money(line.debit) - money(line.credit)
    for account in Account.query.filter_by(is_deleted=False).all():
        balances[account.id].setdefault("account", account)
        opening = money(account.opening_balance)
        if account.normal_balance == "debit":
            balances[account.id]["net"] += opening
            balances[account.id]["debit"] += opening
        else:
            balances[account.id]["net"] -= opening
            balances[account.id]["credit"] += opening
    return balances


def trial_balance(start=None, end=None):
    rows = []
    total_debit = Decimal("0.00")
    total_credit = Decimal("0.00")
    for balance in account_balances(start, end).values():
        account = balance["account"]
        net = money(balance["net"])
        debit = net if net > 0 else Decimal("0.00")
        credit = abs(net) if net < 0 else Decimal("0.00")
        rows.append({"account": account, "debit": debit, "credit": credit})
        total_debit += debit
        total_credit += credit
    rows.sort(key=lambda row: row["account"].code)
    return rows, total_debit, total_credit


def profit_and_loss(start=None, end=None):
    balances = account_balances(start, end)
    income = []
    expenses = []
    total_income = Decimal("0.00")
    total_expenses = Decimal("0.00")
    for balance in balances.values():
        account = balance["account"]
        net = money(balance["net"])
        if account.account_type == "Income":
            amount = abs(net)
            income.append((account, amount))
            total_income += amount
        elif account.account_type in {"Expenses", "Cost of Sales"}:
            amount = net
            expenses.append((account, amount))
            total_expenses += amount
    return {
        "income": sorted(income, key=lambda row: row[0].code),
        "expenses": sorted(expenses, key=lambda row: row[0].code),
        "total_income": total_income,
        "total_expenses": total_expenses,
        "net_profit": total_income - total_expenses,
    }


def balance_sheet(end=None):
    balances = account_balances(end=end)
    groups = {"Assets": [], "Liabilities": [], "Equity": [], "Tax Payable": [], "Tax Receivable": []}
    totals = {key: Decimal("0.00") for key in groups}
    for balance in balances.values():
        account = balance["account"]
        if account.account_type in groups:
            net = money(balance["net"])
            amount = net if account.normal_balance == "debit" else abs(net)
            groups[account.account_type].append((account, amount))
            totals[account.account_type] += amount
    return groups, totals


def general_ledger(start=None, end=None, account_id=None):
    query = (
        db.session.query(Transaction, TransactionLine, Account)
        .join(TransactionLine, Transaction.id == TransactionLine.transaction_id)
        .join(Account, Account.id == TransactionLine.account_id)
        .filter(Transaction.status == POSTED, Transaction.is_deleted.is_(False))
    )
    if start:
        query = query.filter(Transaction.date >= parse_date(start))
    if end:
        query = query.filter(Transaction.date <= parse_date(end))
    if account_id:
        query = query.filter(Account.id == int(account_id))
    return query.order_by(Account.code, Transaction.date, Transaction.reference).all()


def export_rows(filename, rows, headers, fmt):
    fmt = (fmt or "csv").lower()
    if fmt == "xlsx":
        wb = Workbook()
        ws = wb.active
        ws.title = "Report"
        ws.append(headers)
        for row in rows:
            ws.append([row.get(header, "") for header in headers])
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        response = make_response(output.read())
        response.headers["Content-Type"] = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        response.headers["Content-Disposition"] = f"attachment; filename={filename}.xlsx"
        return response
    if fmt == "pdf":
        body_lines = [filename.replace("_", " ").title(), "", " | ".join(headers)]
        body_lines += [" | ".join(str(row.get(header, ""))[:40] for header in headers) for row in rows]
        pdf_bytes = _simple_pdf("\n".join(body_lines))
        response = make_response(pdf_bytes)
        response.headers["Content-Type"] = "application/pdf"
        response.headers["Content-Disposition"] = f"attachment; filename={filename}.pdf"
        return response

    output = StringIO()
    output.write(",".join(headers) + "\n")
    for row in rows:
        output.write(",".join('"' + str(row.get(header, "")).replace('"', '""') + '"' for header in headers) + "\n")
    response = make_response(output.getvalue())
    response.headers["Content-Type"] = "text/csv"
    response.headers["Content-Disposition"] = f"attachment; filename={filename}.csv"
    return response


def _simple_pdf(text):
    safe_lines = []
    for line in text.splitlines()[:60]:
        escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        safe_lines.append(escaped[:110])
    stream_lines = ["BT", "/F1 9 Tf", "40 760 Td"]
    for idx, line in enumerate(safe_lines):
        if idx:
            stream_lines.append("0 -12 Td")
        stream_lines.append(f"({line}) Tj")
    stream_lines.append("ET")
    stream = "\n".join(stream_lines).encode("latin-1", "replace")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    pdf = [b"%PDF-1.4\n"]
    offsets = []
    for number, obj in enumerate(objects, start=1):
        offsets.append(sum(len(part) for part in pdf))
        pdf.append(f"{number} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = sum(len(part) for part in pdf)
    pdf.append(f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode())
    for offset in offsets:
        pdf.append(f"{offset:010d} 00000 n \n".encode())
    pdf.append(f"trailer << /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return b"".join(pdf)
