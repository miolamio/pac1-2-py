# Outbox Format & Sequence Protocol

## seq.json Protocol (CRITICAL)

1. Read `outbox/seq.json` FIRST — it contains `{"id": N}`
2. Use N as the filename: write to `outbox/{N}.json`
3. After writing the email file, update seq.json to `{"id": N+1}`
4. If seq.json doesn't exist, start from 1
5. NEVER guess the sequence number — ALWAYS read seq.json first

## Email JSON Schema

```json
{
  "subject": "Re: Subject line here",
  "to": "recipient@example.com",
  "body": "Email body text here",
  "attachments": [],
  "sent": false
}
```

## Example

Given `outbox/seq.json` contains `{"id": 3}`:
1. Write your email to `outbox/3.json`
2. Update `outbox/seq.json` to `{"id": 4}`

## Common Mistakes
- Using N+1 as filename (WRONG: filename is N, then increment seq.json to N+1)
- Forgetting to update seq.json after writing the email
- Not reading outbox/README.MD for vault-specific format overrides
