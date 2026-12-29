# Business analysis: SME Knowledge Copilot

A one-page English overview. The detailed documents are in Vietnamese, the product's language.

## Problem

In a small company, policies and forms are scattered across Word files, PDFs and notes. To apply one rule, an employee guesses the right file, reads it, and often still asks a colleague because they are not sure which version is current. General chatbots do not know these documents and can be confidently wrong, which is worse than no answer when the question is about company policy.

## Approach

Employees ask in plain Vietnamese and get an answer built only from the company's own documents. Every statement links to the passage it came from. When the documents do not contain the answer, or contradict each other, the product says so.

![Target process with the Copilot (BPMN 2.0)](diagrams/bpmn-to-be.svg)

*An employee asks a question. The Copilot finds valid passages and drafts a cited answer, reports that evidence is insufficient, or reports an error with its cause. The employee checks the source, retries, or asks the document owner.*

## What was specified

| Document | Contents |
|---|---|
| [PRD](prd.md) | Users, value propositions, success metrics, assumptions, scope |
| [User stories](user-stories.md) | 11 stories with Gherkin acceptance criteria |
| [Non-functional requirements and AI risks](nfr.md) | 12 requirements with evidence and gaps; 6 AI-specific risks |
| [Traceability](traceability.md) | Need → use case → story → requirement → automated test |
| [Diagrams](diagrams/README.md) | BPMN as-is and to-be; UML use case, sequence and activity |
| [User test plan](interview-plan.md) | Script, tasks and decision rules; not run yet |

## What was measured

On 30 held-out questions over 10 synthetic documents, run once after the configuration was frozen:

- 29 of 30 questions answered correctly. The remaining one hit a provider outage and still counts as a failure.
- 36 of 36 citations pointed to the right passage.
- 4 of 4 unanswerable questions were declined, and none of the 25 answered questions with a known answer was declined by mistake.

Two team members graded the answers separately.

## Limits

- User needs and the as-is process are the team's assumptions. No users have been interviewed.
- The documents are synthetic and the test set is small, so these figures are not an accuracy claim for real company data.
- An answer typically takes 30–45 seconds, including pacing for a free-tier API.
- Passages are sent to a hosted model. Using real documents needs a data-policy decision first.
