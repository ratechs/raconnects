# Suite DJ7.15.2 → Django/MongoDB module map

Legend: **Ported** = working module in this project · **Replaced** = covered by a Django feature ·
**Not ported** = not included in this first version (the registry in `crm/registry.py` makes adding most of
these a ~20-line job).

## Ported (13 modules + dashboard, calendar, search)

| Suite DJmodule | Django | Notes |
|---|---|---|
| Accounts | `accounts` | industry/type/address, related contacts, deals, cases, quotes |
| Contacts | `contacts` | linked to account |
| Leads | `leads` | kanban board, **convert** to contact/account/opportunity |
| Opportunities | `opportunities` | kanban board, stage→probability, pipeline dashboard |
| Cases | `cases` | auto number, priority, kanban board |
| Tasks, Calls, Meetings, Notes | `tasks`, `calls`, `meetings`, `notes` | attach to any record (activity timeline) |
| Calendar | `/calendar/` | month view of meetings, calls, task due dates |
| Campaigns | `campaigns` | budget/ROI fields; leads link to campaign |
| Documents (+ DocumentRevisions) | `documents` | upload/download via authenticated view; no revision history |
| AOS_Products, AOS_Quotes, AOS_Line_Item_Groups | `products`, `quotes` | line items, discount, tax, totals (no line-item groups) |
| Home dashboard / Charts | `/` | KPIs, funnel, revenue, lead sources, cases |
| Global search (AOD_Index) | `/search/` | substring search across modules (no Lucene index) |
| Import / Export | list page buttons, `import_csv` command | CSV, Suite DJheader aliases |

## Replaced by Django built-ins

| Suite DJ| Django equivalent |
|---|---|
| Users, Employees, UserPreferences | `django.contrib.auth` User + `Profile`; manage in `/admin/` |
| ACL, ACLActions, ACLRoles, Roles, SecurityGroups | `Profile.role` (admin / manager / user / read-only), see `crm/permissions.py` |
| Administration, Configurator, MySettings | `config/settings.py` + environment variables, Django admin |
| Audit, Trackers | Django admin `LogEntry` (admin edits only); no per-field audit yet |
| Schedulers, SchedulersJobs | run management commands from cron / a task queue |
| UpgradeWizard, Relationships, TableDictionary, BeanDictionary | Django migrations / ORM |
| Currencies | single `CRM_CURRENCY_SYMBOL` setting |
| Favorites, SavedSearch | not needed yet (URLs are bookmarkable: filters live in the query string) |

## Not ported (candidates for next iterations)

| Area | Suite DJmodules |
|---|---|
| Automation | AOW_WorkFlow / Actions / Conditions / Processed (workflows) — suggest Django signals + Celery |
| Reporting | AOR_Reports, AOR_Charts, AOR_Fields, AOR_Conditions, AOR_Scheduled_Reports, Spots |
| Email | Emails, EmailMan, EmailMarketing, EmailTemplates, EmailText, EmailAddresses, InboundEmail, OutboundEmailAccounts, AOP_* (case updates/events), ProspectLists, Prospects (targets), CampaignLog, CampaignTrackers |
| Sales extras | AOS_Contracts, AOS_Invoices, AOS_PDF_Templates, AOS_Product_Categories, AOS_Products_Quotes, AOBH_BusinessHours |
| Projects | Project, ProjectTask, AM_ProjectTemplates, AM_TaskTemplates, Holidays/ResourceCalendar |
| Knowledge & feedback | AOK_KnowledgeBase, AOK_Knowledge_Base_Categories, Surveys, SurveyQuestions, SurveyQuestionOptions, SurveyResponses, SurveyQuestionResponses |
| Events | FP_events, FP_Event_Locations, Delegates |
| Maps | jjwg_Maps, jjwg_Markers, jjwg_Areas, jjwg_Address_Cache |
| Calendar sync & integrations | CalendarAccount, iCals, vCals, Connectors, EAPM, OAuth*, ExternalOAuth*, OAuth2* |
| Customisation tooling | ModuleBuilder, Studio, DynamicFields, LabelEditor, Help, MailMerge, MergeRecords |
| Legacy | Bugs, Releases, Groups, SugarFeed, Alerts, Reminders, Activities, History, OptimisticLock |

## Data migration

The project does not read your MySQL database directly. Export each module from Suite DJas CSV
(*List view → Export*) and import with `python manage.py import_csv <module> <file.csv>` (or the **Import**
button). Import order: accounts → contacts → leads → opportunities → cases → the rest.
