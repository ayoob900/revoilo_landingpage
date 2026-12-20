# Demo requests: where they are stored, and 3 test requests

Date: 20 December 2026. Tested on a local copy of the site (`admin.localhost`), not on revoilo.com.

## Where requests are stored

Every demo request is saved as a **Lead** in the CRM (ERPNext, CRM → Lead) **before** any email is sent:

- Source: **Website**. Status: **Lead**. Request type: **Product Enquiry**.
- Name, company, email and mobile go into the Lead's fields. Team size, plan of interest and page language
  go into the Lead's first note.
- If the same email sends another request, it is added as a comment on the existing Lead (ERPNext allows one
  Lead per email address).
- The email to the sales inbox is sent after that. **If email fails, the request is already saved as a Lead**,
  and the visitor still sees the thank-you message. Requests no longer depend on the Error Log.
- Only if saving the Lead itself fails (a real fault) is the request kept in the Error Log, with the email
  still attempted, so it is never lost.

To view them: **CRM → Lead**, filter **Source = Website**.

## The 3 test requests

On the test site no email account is configured, so every email failed. This is the case the client asked about:
all three requests were still saved.

| # | Sent from | Lead | Name | Company | Email | Team size | Plan |
|---|---|---|---|---|---|---|---|
| 1 | Arabic page form | CRM-LEAD-2026-00004 | سارة العتيبي | شركة الاختبار الأولى | demo-test-1@example.com | 1-5 | starter |
| 2 | API (English page values) | CRM-LEAD-2026-00005 | Omar Haddad | Test Company Two | demo-test-2@example.com | 6-20 | growth |
| 3 | Arabic page form | CRM-LEAD-2026-00006 | لينا صالح | شركة الاختبار الثالثة | demo-test-3@example.com | 21+ | enterprise |

All three: status Lead, source Website, request type Product Enquiry; each has its request details in a note.
Screenshot of the Lead list: `test-requests-leads.png`.

Requests 1 and 3 were sent through the real form on the page. Request 2 was sent straight to the same
endpoint the form uses, because the automated browser stalled on that run. The endpoint answered
`{"ok": true}` in 0.2 s. The thank-you message is covered by the form's existing behaviour, but it was not
captured in a screenshot for these three runs.
