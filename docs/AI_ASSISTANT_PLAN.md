# AI Assistant Integration Plan

The built-in assistant is currently deterministic and read-only. It answers common questions from posted accounting records.

Future AI features:

- Transaction category suggestions from descriptions, suppliers, and historical postings.
- Plain-language report explanations for Profit and Loss, Balance Sheet, tax worksheets, and cash flow.
- Monthly executive summaries.
- Anomaly detection for unusual spending, duplicate bills, and unexpected tax movements.
- Natural-language questions such as "How much profit did I make this month?"

Guardrails:

- AI must not directly edit, post, delete, or approve accounting records.
- AI suggestions should create draft recommendations requiring user approval.
- AI responses must cite source records, date ranges, and filters.
- Tax guidance should be treated as a worksheet aid, not legal advice.

Implementation path:

1. Add a provider interface, for example `AssistantProvider.answer(question, context)`.
2. Build context queries from reports and source transactions.
3. Add suggestion tables for proposed categories and anomalies.
4. Add approval workflows before applying any suggestion.

