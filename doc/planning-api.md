# Planning API: design

Planning is an internal web application for managing and viewing team schedules: who works, where and when.

**The database models are the source of truth** (`server/src/server/models/`). This document derives the API from them; when the two disagree, the models win and this document must be fixed.

1. [Data model](#1-data-model)
2. [Resource inventory](#2-resource-inventory)
3. [URI tree](#3-uri-tree)
4. [Endpoint table](#4-endpoint-table)
5. [Response examples](#5-response-examples)
6. [Problem types](#6-problem-types)
7. [Open points](#7-open-points)
8. [Review grid](#8-review-grid)

---

## 1. Data model

```mermaid
erDiagram
    ORGANISATION ||--o{ TEAM : "has 0..n"
    ORGANISATION |o--o{ EMPLOYEE : "employs"
    ORGANISATION ||--o{ INVITATION : "invites admins to"
    TEAM ||--o{ PROJECT : "has 0..n"
    TEAM |o--o{ EMPLOYEE : "has members"
    TEAM ||--o{ RULE : "has"
    PROJECT ||--o{ PARTICIPATION : "has"
    EMPLOYEE ||--o{ PARTICIPATION : "takes part"
    EMPLOYEE ||--o{ EVENT_ENTRY : "declares"
    EVENT ||--o{ EVENT_ENTRY : "types"
    EVENT_ENTRY ||--o| VALIDATION : "is answered by"
    EMPLOYEE ||--o{ SPECIAL_EVENT_ENTRY : "declares"
    SPECIAL_EVENT ||--o{ SPECIAL_EVENT_ENTRY : "types"
    PROJECT |o--o{ RULE : "may be targeted by"
```

**Two independent layers of entries.** A main event (`event_entries`) is recorded per half-day, at most one per half-day. A special event (`special_event_entries`: on-call, info, …) is recorded per whole day, and adds up with the main events of that day and with other special events.

**Hierarchy: 1 organisation → 0..n teams → 0..n projects.** A team without any project is its own single, implicit project: nothing is stored for it, and a rule that targets the team covers it.

**How it is filled, top-down:**

1. A **super-admin** creates an organisation, then invites its admins.
2. An **admin** creates the teams of their organisation, then adds the collaborators (members) to them.

**Roles** are stored in `employees.role`, and the role decides which links are filled. A database check enforces it:

| Role | `organisation_id` | `team_id` | Can |
| --- | --- | --- | --- |
| `super_admin` | empty | empty | create organisations, invite and manage their admins |
| `admin` | required | optional (an admin exists before any team) | manage the teams, projects, members, rules and entries of their organisation |
| `member` | required | required | declare their own entries, read their team |

`organisation_id` and `team_id` look redundant for members, but they cannot disagree: a composite foreign key `(team_id, organisation_id) → teams(id, organisation_id)` makes the team of an employee belong to that employee's organisation.

| Table | Fields | Constraints and deletion behaviour |
| --- | --- | --- |
| `organisations` | name | `name` unique. **Cannot be deleted while it still has teams or employees** (FK `RESTRICT`). Deleting it deletes its pending invitations |
| `teams` | name, organisation_id | `organisation_id` required. `(organisation_id, name)` unique. **Cannot be deleted while it still has employees** (FK `RESTRICT`). Deleting it deletes its projects and rules |
| `projects` | name, team_id | `(team_id, name)` unique. Deleting it deletes its participations and the rules that target it |
| `participations` | project_id, employee_id, since | `(project_id, employee_id)` unique |
| `employees` | first_name, last_name, email, type (`internal` / `external`), role (`super_admin` / `admin` / `member`), is_active, organisation_id, team_id | `email` unique. Role check above. `(team_id, organisation_id)` composite FK. Deleting an employee deletes their entries (both kinds) and participations |
| `events` | code, label, color, count_as_worked, count_as_telework, decount_from_quota, requires_approval, is_active | `code` unique, `color` is `#RRGGBB`. **Cannot be deleted while entries use it** (FK `RESTRICT`): deactivate it instead |
| `special_events` | code, label, color | `code` unique. Whole-day statuses outside the main events: on-call, info, possibly others. **Cannot be deleted while entries use it** (FK `RESTRICT`) |
| `event_entries` | employee_id, event_id, date, period (`morning` / `afternoon`), note, approval_status (`pending` / `approved`) | `(employee_id, date, period)` unique: one entry per half-day |
| `special_event_entries` | employee_id, special_event_id, date, note | `(employee_id, special_event_id, date)` unique: the same special event once per day, but several different ones can add up. No period: always the whole day |
| `validations` | event_entry_id, decided_by_id, decision, reason, decided_at | one validation per entry |
| `rules` | team_id, label, counts (`remote_days` / `worked_days`), period (`month` / `year`), quota_limit, target (`team` / `project` / `employee_type`), project_id, employee_type, is_active | `quota_limit > 0`. `project_id` is set only for `target = project`, `employee_type` only for `target = employee_type` |
| `invitations` | email, organisation_id, token_hash, status, sent_at, expires_at, accepted_at, invited_by_id, employee_id | `token_hash` unique, valid for 7 days. Only the hash of the token is stored |

All tables except `validations` and `invitations` have `created_at` / `updated_at` (UTC).

---

## 2. Resource inventory

| Resource | Kind | Description | Main data | Relations | Who accesses it |
| --- | --- | --- | --- | --- | --- |
| Organisation | Thing | Top level, groups teams | name | Has 0..n teams and its employees (admins and members) | Its employees: read. Super-admin: create, update, delete when it has no team and no employee left |
| Team | Thing | Group of employees sharing a planning | name | Belongs to 1 organisation; has members, 0..n projects, rules | Members: read. Admin of the organisation: create, update, delete when empty |
| Project | Thing | Optional subdivision of a team (e.g. backend, frontend) | name | Belongs to a team; has participations | Team members: read. Admin: create, update, delete |
| Participation | Thing | Link between a member and a project of their team | since | Belongs to a project; points to an employee | Team members: read. Admin: add, remove |
| Employee | Thing | Person using the application | first name, last name, email, type (internal / external), role, active | Belongs to 0..1 organisation and 0..1 team of that organisation, depending on the role; takes part in 0..n projects; owns their entries | Self: read, update names. Teammates: read. Admin: create and manage the members of their organisation. Super-admin: manage admins |
| Event | Thing | Type of status that can be declared (e.g. Remote work, Paid leave) | code, label, color, 3 counting flags, requires approval, active | Used by entries | Everyone: read. Admin: create, update, deactivate |
| Special event | Thing | Whole-day status outside the main events: on-call, info, possibly others | code, label, color | Used by special event entries | Everyone: read. Admin: create, update, delete |
| Event entry | Thing | Event declared by an employee for one half-day | date, period (morning / afternoon), note, approval status | Belongs to an employee; has an event | Author: create, update, delete their own. Teammates: read. Admin: all entries of their organisation |
| Special event entry | Thing | Special event declared by an employee for a whole day, on top of the half-day entries | date, note | Belongs to an employee; has a special event | Author: create, update, delete their own. Teammates: read. Admin: all of their organisation |
| Validation | Business action | An admin's answer to an entry whose event requires approval | decision, reason, decided by, date | Applies to one entry; if rejected, the entry is deleted | Admin: create. Author: read |
| Rule | Thing | Configurable limit that never blocks an entry | label, what is counted, period, limit, target, active | Belongs to a team; may target one of its projects or an employee type | Members: read. Admin: create, update, delete |
| Invitation | Business action | A super-admin invites someone to become an admin of an organisation | email, status, sent / expires / accepted dates | Belongs to an organisation; once accepted, creates the admin in it | Super-admin: create, read, cancel. Invitee: accept |
| Public holiday | Computed view | French public holiday | date, label | Computed for a year (`jours-feries-france`) | Everyone: read |
| Planning | Computed view | Grid employees × half-days of a team for one year; nothing recorded = on site | year, employees, entries, non-working days | Computed from the team's entries and the calendar | Team members, admin: read |
| Counter | Computed view | An employee's usage compared with a rule | period, used, limit, exceeded | Computed from entries and the rules that target the employee | Self: their own. Admin: their organisation's |
| Statistics | Computed view | Monthly and yearly indicators | period, worked days, remote days, on-site rate | Computed from entries | Self: their own. Admin: their organisation's |

---

## 3. URI tree

```mermaid
flowchart LR
    organisations["/organisations"] --> organisationId["/{id}"]
    organisationId --> orgTeams["/teams"]
    organisationId --> orgAdmins["/admins"]
    organisationId --> orgInvitations["/invitations"]

    teams["/teams"] --> teamId["/{id}"]
    teamId --> teamEmployees["/employees"]
    teamId --> teamProjects["/projects"]
    teamId --> teamRules["/rules"]
    teamId --> teamEntries["/event-entries"]
    teamId --> teamSpecialEntries["/special-event-entries"]
    teamId --> teamPlanning["/planning"]
    teamId --> teamCounters["/counters"]
    teamId --> teamStatistics["/statistics"]

    employees["/employees"] --> employeeId["/{id} or /me"]
    employeeId --> employeeEntries["/event-entries"]
    employeeId --> employeeSpecialEntries["/special-event-entries"]
    employeeId --> employeeCounters["/counters"]
    employeeId --> employeeStatistics["/statistics"]

    projects["/projects"] --> projectId["/{id}"]
    projectId --> projectParticipants["/participants"]

    entries["/event-entries"] --> entryId["/{id}"]
    entryId --> validation["/validation"]

    invitations["/invitations"] --> invitationId["/{id}"]
    invitationId --> acceptance["/acceptance"]

    events["/events"] --> eventId["/{id}"]
    specialEvents["/special-events"] --> specialEventId["/{id}"]
    specialEntries["/special-event-entries"] --> specialEntryId["/{id}"]
    participations["/participations"] --> participationId["/{id}"]
    rules["/rules"] --> ruleId["/{id}"]
    holidays["/public-holidays"]

    classDef collection fill:#ffffff,stroke:#0f7b66,stroke-width:2px,color:#0f7b66
    classDef item fill:#ffffff,stroke:#2f7ed8,stroke-width:2px,color:#2f7ed8
    classDef sub fill:#ffffff,stroke:#c88a00,stroke-width:2px,color:#111a2e

    class organisations,teams,employees,projects,entries,invitations,events,specialEvents,specialEntries,participations,rules,holidays collection
    class organisationId,teamId,employeeId,projectId,entryId,invitationId,eventId,specialEventId,specialEntryId,participationId,ruleId item
    class orgTeams,orgAdmins,orgInvitations,teamEmployees,teamProjects,teamRules,teamEntries,teamSpecialEntries,teamPlanning,teamCounters,teamStatistics,employeeEntries,employeeSpecialEntries,employeeCounters,employeeStatistics,projectParticipants,validation,acceptance sub
```

Green: collection. Blue: one item. Yellow: exists only through its parent. 2 levels at most.

### Resource → URI

| Resource | List / create | Read / update / delete |
| --- | --- | --- |
| Organisation | `/organisations` | `/organisations/{id}` |
| Admin | `/organisations/{id}/admins` (list), created through an invitation | `/employees/{id}` |
| Invitation | `/organisations/{id}/invitations` | `/invitations/{id}` |
| Team | `/organisations/{id}/teams` | `/teams/{id}` |
| Member | `/teams/{id}/employees` | `/employees/{id}`, `/employees/me` |
| Project | `/teams/{id}/projects` | `/projects/{id}` |
| Participation | `/projects/{id}/participants` | `/participations/{id}` |
| Event | `/events` | `/events/{id}` |
| Special event | `/special-events` | `/special-events/{id}` |
| Event entry | `/employees/{id}/event-entries` (one employee), `/teams/{id}/event-entries` (whole team, list only) | `/event-entries/{id}` |
| Special event entry | `/employees/{id}/special-event-entries` (one employee), `/teams/{id}/special-event-entries` (whole team, list only) | `/special-event-entries/{id}` |
| Validation | `/event-entries/{id}/validation` | read only |
| Rule | `/teams/{id}/rules` | `/rules/{id}` |
| Public holiday | `/public-holidays` | read only |
| Planning | `/teams/{id}/planning` | read only |
| Counter | `/employees/{id}/counters`, `/teams/{id}/counters` | read only |
| Statistics | `/employees/{id}/statistics`, `/teams/{id}/statistics` | read only |

### Query parameters

All paginated collections also accept `page`, `pageSize` (max 100) and `sort` (`-` prefix for descending).

| URI | Filters | Sort on |
| --- | --- | --- |
| `/organisations` | — | `name` |
| `/organisations/{id}/teams` | — | `name` |
| `/organisations/{id}/admins` | `hasTeam` (`true` / `false`) | `lastName` |
| `/organisations/{id}/invitations` | `status` (`pending` / `accepted` / `expired`) | `sentAt` |
| `/teams/{id}/employees` | `type` (`internal` / `external`), `role` (`admin` / `member`), `projectId`, `active` | `lastName` |
| `/teams/{id}/projects` | — | `name` |
| `/projects/{id}/participants` | — | `lastName` |
| `/events` | `active` | `label`, `code` |
| `/special-events` | — | `label`, `code` |
| `/employees/{id}/event-entries` | `from`, `to` (dates), `eventId` | `date` |
| `/teams/{id}/event-entries` | `from`, `to`, `employeeId`, `projectId`, `eventId`, `approvalStatus` (`pending` / `approved`) | `date` |
| `/employees/{id}/special-event-entries` | `from`, `to` (dates), `specialEventId` | `date` |
| `/teams/{id}/special-event-entries` | `from`, `to`, `employeeId`, `projectId`, `specialEventId` | `date` |
| `/teams/{id}/rules` | `active` | `label` |
| `/teams/{id}/planning` | `year` (required), `projectId`, `employeeId` | `lastName` |
| `/employees/{id}/counters` | `year`, `month` | — |
| `/teams/{id}/counters` | `year`, `month`, `ruleId`, `employeeId`, `exceeded` | — |
| `/employees/{id}/statistics` | `year` (required), `month` | — |
| `/teams/{id}/statistics` | `year` (required), `month`, `projectId` | — |
| `/public-holidays` | `year` (required) | — |

`projectId` filters only make sense for teams that have projects. On a team without projects they are rejected with `422 invalid-filter`.

### URI choices

- Under a parent, we list and create. An existing item is read, updated or deleted at its own root (`/event-entries/{id}`), so we never go deeper than 2 levels.
- The URIs follow the creation flow: the super-admin works under `/organisations` (organisations, invitations of admins), the admin under `/organisations/{id}/teams` and `/teams/{id}/…` (teams, members, projects, rules).
- Admins and members are both employees, read and updated at `/employees/{id}`. `/organisations/{id}/admins` is a filtered view (`role = admin`). Admins are created by accepting an invitation, members directly by an admin under `/teams/{id}/employees`.
- An entry belongs to an employee, so it is created under `/employees/{id}/event-entries`. An admin recording an entry for someone uses the same path.
- Special event entries have their own collection (`/special-event-entries`), next to `/event-entries`: they are a separate layer, per whole day, that never conflicts with the half-day entries.
- `validation`, `acceptance` and `planning` are singular: there is only one per parent.
- `/employees/me` is an alias for the signed-in employee.

---

## 4. Endpoint table

### Conventions

| Topic | Convention |
| --- | --- |
| Format | JSON, `camelCase` properties, `kebab-case` paths |
| Authentication | Every endpoint requires a signed-in employee (`401 /problems/unauthenticated`), except invitation acceptance, which uses the invitation token |
| Authorization | Acting outside one's team, organisation or role returns `403 /problems/forbidden` |
| Pagination | `?page=1&pageSize=20`, `pageSize` max **100**. Lists return `items`, `page`, `pageSize`, `totalItems`, `totalPages` |
| Sorting | `?sort=lastName` ascending, `?sort=-date` descending |
| Dates | Calendar days as ISO 8601 dates (`2027-03-15`, Europe/Paris calendar). Timestamps as ISO 8601 with offset, stored in UTC |
| IDs | Opaque strings (UUID in the database, shortened in the examples). No column is exposed as is |
| Errors | `application/problem+json` with `type`, `title`, `status`, `detail` |
| Body errors | Malformed JSON: `400 /problems/malformed-body`. Missing or invalid field: `422 /problems/invalid-body` |
| Filter errors | Unknown or invalid query parameter, `pageSize` above 100: `422 /problems/invalid-filter` |
| Deletion blocked by data | `409`, with the problem type named in each line (`organisation-not-empty`, `team-not-empty`, `event-in-use`) |

Who: **anyone** = any signed-in employee, **super-admin**, **admin** = admin of the organisation concerned, **member** = employee of the team concerned, **self** = the employee themselves, **invitee** = holder of the invitation token.

### Organisations (super-admin)

| # | Method | Path | Who | Query parameters | Request body | Success | Expected errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `GET` | `/organisations` | super-admin (all), others (their own) | `sort` (default `name`) · `page` · `pageSize` | none | `200` paginated list | `422` invalid-filter |
| 2 | `POST` | `/organisations` | super-admin | — | `name` | `201` + `Location: /organisations/{id}` | `409` organisation-name-taken · `422` invalid-body |
| 3 | `GET` | `/organisations/{id}` | super-admin, its employees | — | none | `200` organisation | `404` not-found |
| 4 | `PATCH` | `/organisations/{id}` | super-admin | — | `name` | `200` organisation | `404` not-found · `409` organisation-name-taken · `422` invalid-body |
| 5 | `DELETE` | `/organisations/{id}` | super-admin | — | none | `204`, its pending invitations are deleted | `404` not-found · `409` organisation-not-empty |
| 6 | `GET` | `/organisations/{id}/admins` | super-admin, its employees | `hasTeam` · `sort` (default `lastName`) · `page` · `pageSize` | none | `200` paginated list | `404` not-found · `422` invalid-filter |

### Invitations of admins (super-admin)

| # | Method | Path | Who | Query parameters | Request body | Success | Expected errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 7 | `GET` | `/organisations/{id}/invitations` | super-admin | `status` · `sort` (default `-sentAt`) · `page` · `pageSize` | none | `200` paginated list | `404` not-found · `422` invalid-filter |
| 8 | `POST` | `/organisations/{id}/invitations` | super-admin | — | `email` | `201` + `Location: /invitations/{id}` | `404` not-found · `409` email-already-used · `409` invitation-already-pending · `422` invalid-body |
| 9 | `GET` | `/invitations/{id}` | super-admin, invitee | — | none | `200` invitation | `404` not-found |
| 10 | `DELETE` | `/invitations/{id}` | super-admin | — | none | `204` | `404` not-found · `409` invitation-not-pending |
| 11 | `POST` | `/invitations/{id}/acceptance` | invitee | — | `firstName`, `lastName`, `type` | `201` + `Location: /employees/{id}`: creates the employee with `role: admin` in the invitation's organisation, without a team | `404` not-found · `409` invitation-not-pending · `410` invitation-expired · `409` email-already-used · `422` invalid-body |

### Teams (admin)

| # | Method | Path | Who | Query parameters | Request body | Success | Expected errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 12 | `GET` | `/organisations/{id}/teams` | its employees | `sort` (default `name`) · `page` · `pageSize` | none | `200` paginated list | `404` not-found · `422` invalid-filter |
| 13 | `POST` | `/organisations/{id}/teams` | admin | — | `name` | `201` + `Location: /teams/{id}` | `404` not-found · `409` team-name-taken · `422` invalid-body |
| 14 | `GET` | `/teams/{id}` | member, admin | — | none | `200` team | `404` not-found |
| 15 | `PATCH` | `/teams/{id}` | admin | — | `name` | `200` team | `404` not-found · `409` team-name-taken · `422` invalid-body |
| 16 | `DELETE` | `/teams/{id}` | admin | — | none | `204` | `404` not-found · `409` team-not-empty |

### Employees

| # | Method | Path | Who | Query parameters | Request body | Success | Expected errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 17 | `GET` | `/teams/{id}/employees` | member, admin | `type` · `role` · `projectId` · `active` · `sort` (default `lastName`) · `page` · `pageSize` | none | `200` paginated list | `404` not-found · `422` invalid-filter |
| 18 | `POST` | `/teams/{id}/employees` | admin | — | `firstName`, `lastName`, `email`, `type` | `201` + `Location: /employees/{id}`: a `member` of this team and of its organisation | `404` not-found · `409` email-already-used · `422` invalid-body |
| 19 | `GET` | `/employees/me` | anyone | — | none | `200` employee | — |
| 20 | `GET` | `/employees/{id}` | self, member, admin, super-admin | — | none | `200` employee | `404` not-found |
| 21 | `PATCH` | `/employees/{id}` | self (names), admin (members of their organisation), super-admin (admins) | — | `firstName`, `lastName`, `type`, `isActive`, `teamId`, `role` (`admin` / `member`, super-admin only) (all optional) | `200` employee | `404` not-found · `422` team-not-in-organisation · `422` team-required · `422` invalid-body |
| 22 | `DELETE` | `/employees/{id}` | admin (members), super-admin (admins) | — | none | `204`, their entries and participations are deleted | `404` not-found |

### Projects and participations (admin)

| # | Method | Path | Who | Query parameters | Request body | Success | Expected errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 23 | `GET` | `/teams/{id}/projects` | member, admin | `sort` (default `name`) · `page` · `pageSize` | none | `200` paginated list (empty: the team is its own project) | `404` not-found · `422` invalid-filter |
| 24 | `POST` | `/teams/{id}/projects` | admin | — | `name` | `201` + `Location: /projects/{id}` | `404` not-found · `409` project-name-taken · `422` invalid-body |
| 25 | `GET` | `/projects/{id}` | member, admin | — | none | `200` project | `404` not-found |
| 26 | `PATCH` | `/projects/{id}` | admin | — | `name` | `200` project | `404` not-found · `409` project-name-taken · `422` invalid-body |
| 27 | `DELETE` | `/projects/{id}` | admin | — | none | `204`, its participations and the rules that target it are deleted | `404` not-found |
| 28 | `GET` | `/projects/{id}/participants` | member, admin | `sort` (default `lastName`) · `page` · `pageSize` | none | `200` paginated list | `404` not-found · `422` invalid-filter |
| 29 | `POST` | `/projects/{id}/participants` | admin | — | `employeeId` | `201` + `Location: /participations/{id}` | `404` not-found · `409` already-participant · `422` employee-not-in-team |
| 30 | `DELETE` | `/participations/{id}` | admin | — | none | `204` | `404` not-found |

### Events and special events

| # | Method | Path | Who | Query parameters | Request body | Success | Expected errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 31 | `GET` | `/events` | anyone | `active` · `sort` (default `label`) · `page` · `pageSize` | none | `200` paginated list | `422` invalid-filter |
| 32 | `POST` | `/events` | admin | — | `code`, `label`, `color`, `countAsWorked`, `countAsTelework`, `decountFromQuota`, `requiresApproval` | `201` + `Location: /events/{id}` | `409` event-code-taken · `422` invalid-body |
| 33 | `GET` | `/events/{id}` | anyone | — | none | `200` event | `404` not-found |
| 34 | `PATCH` | `/events/{id}` | admin | — | any of the creation fields, `isActive` | `200` event | `404` not-found · `409` event-code-taken · `422` invalid-body |
| 35 | `DELETE` | `/events/{id}` | admin | — | none | `204` | `404` not-found · `409` event-in-use |
| 36 | `GET` | `/special-events` | anyone | `sort` (default `label`) · `page` · `pageSize` | none | `200` paginated list | `422` invalid-filter |
| 37 | `POST` | `/special-events` | admin | — | `code`, `label`, `color` | `201` + `Location: /special-events/{id}` | `409` event-code-taken · `422` invalid-body |
| 38 | `GET` | `/special-events/{id}` | anyone | — | none | `200` special event | `404` not-found |
| 39 | `PATCH` | `/special-events/{id}` | admin | — | `code`, `label`, `color` (all optional) | `200` special event | `404` not-found · `409` event-code-taken · `422` invalid-body |
| 40 | `DELETE` | `/special-events/{id}` | admin | — | none | `204` | `404` not-found · `409` special-event-in-use |

### Event entries and validations

| # | Method | Path | Who | Query parameters | Request body | Success | Expected errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 41 | `GET` | `/employees/{id}/event-entries` | self, member, admin | `from` · `to` · `eventId` · `sort` (default `date`) · `page` · `pageSize` | none | `200` paginated list | `404` not-found · `422` invalid-filter |
| 42 | `POST` | `/employees/{id}/event-entries` | self, admin | — | `eventId`, `date`, `period`, `note` (optional) | `201` + `Location: /event-entries/{id}` | `404` not-found · `409` period-already-taken · `422` non-working-day · `422` event-inactive · `422` invalid-body |
| 43 | `GET` | `/teams/{id}/event-entries` | member, admin | `from` · `to` · `employeeId` · `projectId` · `eventId` · `approvalStatus` · `sort` (default `date`) · `page` · `pageSize` | none | `200` paginated list | `404` not-found · `422` invalid-filter |
| 44 | `GET` | `/event-entries/{id}` | self, member, admin | — | none | `200` event entry | `404` not-found |
| 45 | `PATCH` | `/event-entries/{id}` | author, admin | — | `eventId`, `date`, `period`, `note` (all optional) | `200` event entry | `404` not-found · `409` period-already-taken · `422` non-working-day · `422` event-inactive |
| 46 | `DELETE` | `/event-entries/{id}` | author, admin | — | none | `204` | `404` not-found |
| 47 | `POST` | `/event-entries/{id}/validation` | admin | — | `decision` (`approved` / `rejected`), `reason` (optional) | approved: `201` + `Location` · rejected: `204`, the entry is deleted | `404` not-found · `409` entry-not-pending · `422` invalid-body |
| 48 | `GET` | `/event-entries/{id}/validation` | author, admin | — | none | `200` validation | `404` not-found |

### Special event entries (whole day)

| # | Method | Path | Who | Query parameters | Request body | Success | Expected errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 49 | `GET` | `/employees/{id}/special-event-entries` | self, member, admin | `from` · `to` · `specialEventId` · `sort` (default `date`) · `page` · `pageSize` | none | `200` paginated list | `404` not-found · `422` invalid-filter |
| 50 | `POST` | `/employees/{id}/special-event-entries` | self, admin | — | `specialEventId`, `date`, `note` (optional) | `201` + `Location: /special-event-entries/{id}` | `404` not-found · `409` special-event-already-recorded · `422` invalid-body |
| 51 | `GET` | `/teams/{id}/special-event-entries` | member, admin | `from` · `to` · `employeeId` · `projectId` · `specialEventId` · `sort` (default `date`) · `page` · `pageSize` | none | `200` paginated list | `404` not-found · `422` invalid-filter |
| 52 | `GET` | `/special-event-entries/{id}` | self, member, admin | — | none | `200` special event entry | `404` not-found |
| 53 | `PATCH` | `/special-event-entries/{id}` | author, admin | — | `specialEventId`, `date`, `note` (all optional) | `200` special event entry | `404` not-found · `409` special-event-already-recorded · `422` invalid-body |
| 54 | `DELETE` | `/special-event-entries/{id}` | author, admin | — | none | `204` | `404` not-found |

### Rules (admin)

| # | Method | Path | Who | Query parameters | Request body | Success | Expected errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 55 | `GET` | `/teams/{id}/rules` | member, admin | `active` · `sort` (default `label`) · `page` · `pageSize` | none | `200` paginated list | `404` not-found · `422` invalid-filter |
| 56 | `POST` | `/teams/{id}/rules` | admin | — | `label`, `counts` (`remoteDays` / `workedDays`), `period` (`month` / `year`), `limit`, `target` (`team` / `project` + `projectId` / `employeeType` + value), `isActive` | `201` + `Location: /rules/{id}` | `404` not-found · `422` project-not-in-team · `422` invalid-body |
| 57 | `GET` | `/rules/{id}` | member, admin | — | none | `200` rule | `404` not-found |
| 58 | `PATCH` | `/rules/{id}` | admin | — | any of the creation fields | `200` rule | `404` not-found · `422` project-not-in-team · `422` invalid-body |
| 59 | `DELETE` | `/rules/{id}` | admin | — | none | `204` | `404` not-found |

### Computed views

| # | Method | Path | Who | Query parameters | Request body | Success | Expected errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 60 | `GET` | `/teams/{id}/planning` | member, admin | `year` (required) · `projectId` · `employeeId` · `sort` (default `lastName`) · `page` · `pageSize` | none | `200` planning | `404` not-found · `422` invalid-filter |
| 61 | `GET` | `/employees/{id}/counters` | self, admin | `year` · `month` | none | `200` list | `404` not-found · `422` invalid-filter |
| 62 | `GET` | `/teams/{id}/counters` | admin | `year` · `month` · `ruleId` · `employeeId` · `exceeded` · `page` · `pageSize` | none | `200` paginated list | `404` not-found · `422` invalid-filter |
| 63 | `GET` | `/employees/{id}/statistics` | self, admin | `year` (required) · `month` | none | `200` statistics | `404` not-found · `422` invalid-filter |
| 64 | `GET` | `/teams/{id}/statistics` | admin | `year` (required) · `month` · `projectId` | none | `200` statistics | `404` not-found · `422` invalid-filter |
| 65 | `GET` | `/public-holidays` | anyone | `year` (required) | none | `200` list (11 items, not paginated) | `422` invalid-filter |

### Endpoint choices

- **Deletions that would break data fail instead of cascading.** An organisation with teams or employees (`organisation-not-empty`), a team with employees (`team-not-empty`) and an event used by entries (`event-in-use`) cannot be deleted. Deleting an organisation therefore goes bottom-up: move or delete the members, delete the teams, delete the admins, then the organisation. Deactivating an event (`isActive: false`) is the normal way to retire it.
- **An organisation starts empty.** The super-admin creates it with a name only; its admins create the teams afterwards. An admin can exist without a team; a member cannot.
- **Role changes stay inside the organisation.** The super-admin can turn a member into an admin and back (`role`), never into a super-admin. Turning an admin without a team into a member requires a `teamId` in the same request (`422 team-required`).
- **A team without projects is its own project**: `GET /teams/{id}/projects` returns an empty list, the planning and statistics cover the whole team, and rules use `target: team`.
- **Special events add up.** A special event entry covers the whole day and never conflicts with the half-day entries: the same day can have `Remote work` in the morning, `Paid leave` in the afternoon, plus `On-call` and `Info`. Only the same special event twice on the same day is refused (`409 special-event-already-recorded`). Weekends and public holidays are allowed (e.g. on-call).
- **One entry per half-day.** A full day is two entries (`morning` and `afternoon`). A retried `POST` gets `409 period-already-taken` instead of creating a duplicate.
- **Approval.** An entry whose event has `requiresApproval` is created with `approvalStatus: pending`, otherwise `approved`. The field is read only: it changes only through `POST /event-entries/{id}/validation`. A rejected entry is deleted (`204`).
- **Exceeding a quota never blocks.** Creating or updating an entry answers `201` / `200` with a `quotaWarnings` list that the frontend shows as a marker.
- **Computed views are `GET` only.** `public-holidays` has at most 11 items per year, so it is not paginated.

---

## 5. Response examples

**Paginated list** (lines 1, 6, 7, 12, 17, 23, 28, 31, 36, 41, 43, 49, 51, 55, 62):

```json
{
  "items": [ "…one representation per item…" ],
  "page": 1,
  "pageSize": 20,
  "totalItems": 42,
  "totalPages": 3
}
```

**No body**: lines 5, 10, 16, 22, 27, 30, 35, 40, 46, 54, 59, and 47 when rejected (`204`).

**#1 `GET /organisations`** (items) · **#2 `POST /organisations`** (`201`, `Location: /organisations/org_y1`) · **#3 `GET /organisations/{id}`** · **#4 `PATCH /organisations/{id}`**

```json
{ "id": "org_y1", "name": "Ynov", "teamCount": 0, "adminCount": 0, "createdAt": "2027-01-11T08:30:00Z" }
```

**#7 `GET /organisations/{id}/invitations`** (items) · **#8 `POST /organisations/{id}/invitations`** (`201`, `Location: /invitations/inv_7c1e`) · **#9 `GET /invitations/{id}`**

```json
{ "id": "inv_7c1e", "organisationId": "org_y1", "email": "alex.martin@example.com", "status": "pending", "sentAt": "2027-01-11T09:02:00Z", "expiresAt": "2027-01-18T09:02:00Z", "acceptedAt": null }
```

`status` is computed: a `pending` invitation whose `expiresAt` has passed is returned as `expired`. The token itself is only in the email, never in a response.

**#11 `POST /invitations/{id}/acceptance`** → `201`, `Location: /employees/emp_51ab`

```json
{ "invitationId": "inv_7c1e", "acceptedAt": "2027-01-12T07:45:00Z", "employeeId": "emp_51ab", "organisationId": "org_y1" }
```

**#12 `GET /organisations/{id}/teams`** (items) · **#13 `POST /organisations/{id}/teams`** (`201`, `Location: /teams/team_a1`) · **#14 `GET /teams/{id}`** · **#15 `PATCH /teams/{id}`**

```json
{ "id": "team_a1", "organisationId": "org_y1", "name": "Team A", "employeeCount": 12, "projectCount": 2, "createdAt": "2027-01-12T08:00:00Z" }
```

**#19 `GET /employees/me`** · **#20 `GET /employees/{id}`** · **#21 `PATCH /employees/{id}`** · **#18 `POST /teams/{id}/employees`** (`201`, `Location: /employees/emp_88cd`)

```json
{
  "id": "emp_88cd",
  "firstName": "Sam",
  "lastName": "Petit",
  "email": "sam.petit@example.com",
  "type": "external",
  "role": "member",
  "isActive": true,
  "organisationId": "org_y1",
  "teamId": "team_a1",
  "projectIds": ["prj_back"]
}
```

An admin has `"role": "admin"` and may have `"teamId": null`. A super-admin has both `organisationId` and `teamId` set to `null`.

**#6 `GET /organisations/{id}/admins`** · **#17 `GET /teams/{id}/employees?projectId=prj_back`** (items, short form)

```json
{ "id": "emp_88cd", "firstName": "Sam", "lastName": "Petit", "type": "external", "role": "member", "isActive": true, "teamId": "team_a1", "projectIds": ["prj_back"] }
```

**#23 `GET /teams/{id}/projects`** (items) · **#24 `POST /teams/{id}/projects`** (`201`, `Location: /projects/prj_back`) · **#25 `GET /projects/{id}`** · **#26 `PATCH /projects/{id}`**

```json
{ "id": "prj_back", "teamId": "team_a1", "name": "Backend", "participantCount": 5 }
```

**#28 `GET /projects/{id}/participants`** (items) · **#29 `POST /projects/{id}/participants`** (`201`, `Location: /participations/par_19`)

```json
{ "id": "par_19", "projectId": "prj_back", "employeeId": "emp_88cd", "since": "2027-02-01" }
```

**#31 `GET /events`** (items) · **#32 `POST /events`** (`201`, `Location: /events/evt_tt`) · **#33 `GET /events/{id}`** · **#34 `PATCH /events/{id}`**

```json
{
  "id": "evt_tt",
  "code": "TT",
  "label": "Remote work",
  "color": "#2F7ED8",
  "countAsWorked": true,
  "countAsTelework": true,
  "decountFromQuota": true,
  "requiresApproval": false,
  "isActive": true
}
```

**#36 `GET /special-events`** (items) · **#37 `POST /special-events`** (`201`) · **#38 `GET /special-events/{id}`**

```json
{ "id": "sev_oncall", "code": "AST", "label": "On-call", "color": "#C88A00" }
```

**#41 `GET /employees/{id}/event-entries`** · **#43 `GET /teams/{id}/event-entries`** (items) · **#44 `GET /event-entries/{id}`**

```json
{
  "id": "ent_904",
  "employeeId": "emp_88cd",
  "event": { "id": "evt_cp", "code": "CP", "label": "Paid leave", "color": "#0F7B66" },
  "date": "2027-03-15",
  "period": "morning",
  "note": "Child is sick",
  "approvalStatus": "pending",
  "createdAt": "2027-03-14T17:20:00Z"
}
```

**#42 `POST /employees/{id}/event-entries`** → `201`, `Location: /event-entries/ent_905` · **#45 `PATCH /event-entries/{id}`** → `200`

```json
{
  "id": "ent_905",
  "employeeId": "emp_88cd",
  "event": { "id": "evt_tt", "code": "TT", "label": "Remote work", "color": "#2F7ED8" },
  "date": "2027-03-16",
  "period": "morning",
  "note": null,
  "approvalStatus": "approved",
  "createdAt": "2027-03-14T17:22:00Z",
  "quotaWarnings": [
    { "ruleId": "rul_tt_month", "label": "Remote work per month", "used": 8.5, "limit": 8 }
  ]
}
```

**#47 `POST /event-entries/{id}/validation`** (approved: `201`, `Location: /event-entries/ent_904/validation`) · **#48 `GET /event-entries/{id}/validation`**

```json
{ "eventEntryId": "ent_904", "decision": "approved", "reason": null, "decidedBy": "emp_51ab", "decidedAt": "2027-03-15T08:05:00Z" }
```

**#49 `GET /employees/{id}/special-event-entries`** · **#51 `GET /teams/{id}/special-event-entries`** (items) · **#52 `GET /special-event-entries/{id}`** · **#50 `POST /employees/{id}/special-event-entries`** (`201`, `Location: /special-event-entries/sen_12`) · **#53 `PATCH /special-event-entries/{id}`**

```json
{
  "id": "sen_12",
  "employeeId": "emp_88cd",
  "specialEvent": { "id": "sev_oncall", "code": "AST", "label": "On-call", "color": "#C88A00" },
  "date": "2027-03-15",
  "note": null,
  "createdAt": "2027-03-10T16:00:00Z"
}
```

**#55 `GET /teams/{id}/rules`** (items) · **#56 `POST /teams/{id}/rules`** (`201`, `Location: /rules/rul_tt_month`) · **#57 `GET /rules/{id}`** · **#58 `PATCH /rules/{id}`**

```json
{
  "id": "rul_tt_month",
  "teamId": "team_a1",
  "label": "Remote work per month",
  "counts": "remoteDays",
  "period": "month",
  "limit": 8,
  "target": { "type": "employeeType", "employeeType": "internal" },
  "isActive": true
}
```

`limit` is stored as `quota_limit` (`limit` is a reserved SQL word). It accepts half-days (`8.5`).

**#60 `GET /teams/{id}/planning?year=2027`**

```json
{
  "teamId": "team_a1",
  "year": 2027,
  "nonWorkingDays": [
    { "date": "2027-01-01", "reason": "publicHoliday", "label": "Jour de l'an" },
    { "date": "2027-01-02", "reason": "weekend" }
  ],
  "employees": [
    {
      "employeeId": "emp_88cd",
      "firstName": "Sam",
      "lastName": "Petit",
      "entries": [
        { "entryId": "ent_904", "date": "2027-03-15", "period": "morning", "eventId": "evt_cp", "approvalStatus": "pending", "note": "Child is sick" },
        { "entryId": "ent_905", "date": "2027-03-16", "period": "morning", "eventId": "evt_tt", "approvalStatus": "approved", "note": null }
      ],
      "specialEntries": [
        { "entryId": "sen_12", "date": "2027-03-15", "specialEventId": "sev_oncall", "note": null }
      ]
    }
  ],
  "page": 1, "pageSize": 20, "totalItems": 12, "totalPages": 1
}
```

Half-days without an entry are not listed: they mean "on site". Special entries are listed per day, next to the half-day entries.

**#61 `GET /employees/{id}/counters?year=2027&month=3`** · **#62 `GET /teams/{id}/counters`** (same items, paginated)

```json
{
  "items": [
    { "employeeId": "emp_88cd", "ruleId": "rul_tt_month", "label": "Remote work per month", "periodStart": "2027-03-01", "periodEnd": "2027-03-31", "used": 8.5, "limit": 8, "exceeded": true }
  ]
}
```

Only entries whose event has `decountFromQuota` are counted: `remoteDays` counts those with `countAsTelework`, `workedDays` those with `countAsWorked`. Each half-day counts 0.5. Pending entries count.

**#63 `GET /employees/{id}/statistics?year=2027&month=3`** · **#64 `GET /teams/{id}/statistics`** (same shape, `teamId` instead of `employeeId`)

```json
{
  "employeeId": "emp_88cd",
  "periodStart": "2027-03-01",
  "periodEnd": "2027-03-31",
  "workingDays": 22,
  "workedDays": 21,
  "onsiteDays": 12.5,
  "onsiteRate": 0.57,
  "remoteDays": 8.5
}
```

**#65 `GET /public-holidays?year=2027`**

```json
{
  "year": 2027,
  "items": [
    { "date": "2027-01-01", "label": "Jour de l'an" },
    { "date": "2027-03-29", "label": "Lundi de Pâques" },
    { "date": "2027-05-06", "label": "Ascension" }
  ]
}
```

**Error example**: `DELETE /organisations/org_y1` while it still has teams

```json
{
  "type": "/problems/organisation-not-empty",
  "title": "Organisation not empty",
  "status": 409,
  "detail": "Organisation org_y1 still has 3 teams and 2 admins. Delete them first.",
  "instance": "/organisations/org_y1"
}
```

---

## 6. Problem types

| Status | `type` | When | Enforced by |
| --- | --- | --- | --- |
| 400 | `/problems/malformed-body` | The body is not valid JSON | API |
| 401 | `/problems/unauthenticated` | No valid session or invitation token | API |
| 403 | `/problems/forbidden` | The employee acts outside their team, organisation or role | API |
| 404 | `/problems/not-found` | The resource does not exist or is not visible to the employee | API |
| 409 | `/problems/organisation-name-taken` | Another organisation has this name | DB unique |
| 409 | `/problems/organisation-not-empty` | The organisation still has teams or employees | DB `RESTRICT` |
| 409 | `/problems/team-name-taken` | Another team of the organisation has this name | DB unique |
| 409 | `/problems/team-not-empty` | The team still has employees | DB `RESTRICT` |
| 409 | `/problems/email-already-used` | An employee already has this email (case-insensitive) | DB unique + service |
| 422 | `/problems/team-not-in-organisation` | The team belongs to another organisation than the employee | DB composite FK |
| 422 | `/problems/team-required` | A member without a team (e.g. an admin without team turned into a member) | DB check |
| 409 | `/problems/project-name-taken` | Another project of the team has this name | DB unique |
| 409 | `/problems/already-participant` | The employee already takes part in this project | DB unique |
| 422 | `/problems/employee-not-in-team` | The employee is not a member of the project's team | service |
| 409 | `/problems/event-code-taken` | Another event (or another special event) has this code | DB unique |
| 409 | `/problems/event-in-use` | Entries still use this event: deactivate it instead | DB `RESTRICT` |
| 409 | `/problems/special-event-already-recorded` | The employee already has this special event on this day | DB unique |
| 409 | `/problems/special-event-in-use` | Special event entries still use this special event | DB `RESTRICT` |
| 409 | `/problems/period-already-taken` | The employee already has an entry for this half-day | DB unique |
| 422 | `/problems/non-working-day` | Entry on a weekend or a public holiday | service |
| 422 | `/problems/event-inactive` | The event is deactivated | service |
| 409 | `/problems/entry-not-pending` | The entry does not need approval or was already approved | service |
| 422 | `/problems/project-not-in-team` | The rule targets a project of another team | service |
| 409 | `/problems/invitation-already-pending` | A pending invitation already exists for this email | service |
| 409 | `/problems/invitation-not-pending` | The invitation was already accepted | service |
| 410 | `/problems/invitation-expired` | The invitation expired | service |
| 422 | `/problems/invalid-body` | A required field is missing or a value is invalid (e.g. `color` not `#RRGGBB`, `limit` ≤ 0) | Pydantic + DB check |
| 422 | `/problems/invalid-filter` | Invalid query parameter, or `pageSize` above 100 | API |

"Enforced by" says where the check lives. A DB constraint is the last line of defence: the service checks first to return a clear problem, and maps any remaining `IntegrityError` to the same status.

---

## 7. Open points

Decisions the models do not settle yet. Each one changes the API above.

| # | Point | Current state in the models | Effect on the API |
| --- | --- | --- | --- |
| 1 | Creating the first super-admin | `role = super_admin` exists, but nothing creates one | Not through the API: a seed or CLI command |
| 2 | Signing in | No password or SSO field on `employees` | Collaborators added by an admin (line 18) have no way to sign in yet, unlike admins who come through an invitation |
| 3 | Events are global | `events` has no `team_id` or `organisation_id`, and `code` is unique across the database | Every admin of every organisation edits the same list |
| 4 | First project of a team | When a team creates its first project, its members have no participation | They stay in the team planning but match no `projectId` filter |
| 5 | Full day for main events | `period` is `morning` / `afternoon` only | A full day of leave or remote work is two entries |
| 6 | Counting special events | `rules.counts` only knows `remote_days` / `worked_days`, from main events | No rule or statistic on on-call days yet |
| 7 | Rules on special events | Nothing says which special events are allowed on which day (e.g. on-call refused on a day of absence, as in the brainstorming) | Every special event is accepted on every day |

---

## 8. Review grid

| # | I check that… | Yes / no |
| --- | --- | --- |
| 1 | paths are **plural nouns**, lowercase, no verb or extension | Yes. Singular singletons (`validation`, `acceptance`, `planning`) are justified: one per parent |
| 2 | sub-resources have **2 levels at most** and a real parent-child link | Yes |
| 3 | business actions are **resources** (no `/cancelX`, no `PATCH` on a status) | Yes: `validation`, `acceptance`; `approvalStatus` is read only |
| 4 | each **method** matches its effect (GET changes nothing; is a retry safe?) | Yes, see "Endpoint choices" |
| 5 | each success has the **right status**: 201 + `Location` on creation, 204 without body | Yes |
| 6 | each line lists its **errors** (400, 404, 409, 422…) with a problem details `type` | Yes, and section 6 says where each is enforced |
| 7 | each collection has **pagination** (with a max size), filters and useful sorting | Yes, `pageSize` ≤ 100. Exception: `public-holidays` (≤ 11 items) |
| 8 | representations are **not the tables**: no internal column exposed | Yes: opaque IDs, nested `event`, renamed fields (`limit`), computed fields (`employeeCount`, `quotaWarnings`), no `token_hash` |
| 9 | **ISO 8601** dates with time zone, **one** naming convention | Yes: dates and UTC timestamps, `camelCase` JSON, `kebab-case` paths |
