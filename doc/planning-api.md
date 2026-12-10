# Planning API: design

Planning is an internal web application for managing and viewing team schedules: who works, where and when.
This document gathers the whole design, done on paper, without code:

1. [Step 1: resource inventory](#1-step-1-resource-inventory)
2. [Step 2: URI tree](#2-step-2-uri-tree)
3. [Step 3: endpoint table](#3-step-3-endpoint-table)
4. [Response examples](#4-response-examples)
5. [Problem types](#5-problem-types)
6. [Review grid](#6-review-grid)

---

## 1. Step 1: resource inventory

| Resource | Kind | Description | Main data | Relations | Who accesses it |
| --- | --- | --- | --- | --- | --- |
| User | Thing | Person using the application | first name, last name, email, employment type (internal / contractor), super-admin (yes / no) | Member of exactly 1 team; manages 0 or more teams (via Administration); takes part in 0 or more projects of their team (via Participation); owns their entries | Self: read, update profile. Teammates: read. Team admin: create, update, remove |
| Invitation | Business action | The super-admin invites someone to become an admin | email, date, status (pending, accepted, expired) | Sent by the super-admin; once accepted, creates an admin user and their first team | Super-admin: create, read, cancel. Invitee: accept |
| Team | Thing | Group of people sharing a planning | name | Has members and 1 or more admins (via Administration); has its projects, status types and rules | Members: read. Admin: create, update, delete |
| Administration | Thing | Link between an admin and a team they manage; an admin can manage several teams | start date | Belongs to a team; points to a user | Team members: read. Team admin: appoint, remove an admin |
| Project | Thing | Subdivision of a team (e.g. backend, frontend); some members have no project | name | Belongs to a team; has participations | Team members: read. Admin: create, update, delete |
| Participation | Thing | Link between a member and a project of their team | start date | Belongs to a project; points to a user of the same team | Team members: read. Admin: add, remove |
| Status type | Thing | Type built by the admin from 4 flags (e.g. Remote work, Paid leave, On-call) | label, worked, onsite, onCall, decountOnQuota, requiresApproval, active | Belongs to a team; used by its members' entries | Team members: read. Admin: create, update, deactivate |
| Entry | Thing | Status declared by a person for a half-day or a full day | date, period (morning / afternoon / fullDay), note, approval status (approved / pending) | Belongs to a user; has a status type of their team | Author: create, update, delete their own. Teammates: read. Admin: create, update, delete those of their team |
| Validation | Business action | An admin's answer to an entry whose type requires approval | decision (approved / rejected), date, reason | Applies to one entry; if rejected, the entry is deleted | Admin of the author's team: create. Author: read |
| Public holiday | Computed view | French public holiday, where only on-call can be recorded | date, label | Computed for a year (fixed dates + Easter-based dates) | Everyone: read only |
| Rule | Thing | Configurable limit that never blocks an entry | label, what is counted (remote days, worked days or on-call days, among entries whose type has decountOnQuota = yes), period (month / year), limit, target (team, project or employment type), active | Belongs to a team; may target one of its projects or an employment type | Admin: create, update, enable, disable, delete. Members: read |
| Counter | Computed view | A person's usage compared with a rule, with the overrun | period, used, limit, exceeded | Computed from a user's entries and the rules that target them | Self: read their own. Admin: those of their teams (read only) |
| Planning | Computed view | Grid of people × half-days of a team for one year; nothing recorded = on site | year, people, half-days, statuses, public holidays and weekends | Computed from the entries of a team's members and the calendar; filterable by project or user | Team members: read only |
| Statistics | Computed view | Monthly and yearly indicators | period (month / year), on-site rate, remote days, on-call days | Computed from entries | User: their own. Admin: those of their teams (read only) |

---

## 2. Step 2: URI tree

```mermaid
flowchart LR
    teams["/teams"] --> teamId["/{id}"]
    teamId --> teamMembers["/members"]
    teamId --> teamAdmins["/admins"]
    teamId --> teamProjects["/projects"]
    teamId --> teamStatusTypes["/status-types"]
    teamId --> teamRules["/rules"]
    teamId --> teamEntries["/entries"]
    teamId --> teamPlanning["/planning"]
    teamId --> teamCounters["/counters"]
    teamId --> teamStatistics["/statistics"]

    users["/users"] --> userId["/{id} or /me"]
    userId --> userEntries["/entries"]
    userId --> userCounters["/counters"]
    userId --> userStatistics["/statistics"]

    projects["/projects"] --> projectId["/{id}"]
    projectId --> projectParticipants["/participants"]

    entries["/entries"] --> entryId["/{id}"]
    entryId --> validation["/validation"]

    invitations["/invitations"] --> invitationId["/{id}"]
    invitationId --> acceptance["/acceptance"]

    administrations["/administrations"] --> administrationId["/{id}"]
    participations["/participations"] --> participationId["/{id}"]
    statusTypes["/status-types"] --> statusTypeId["/{id}"]
    rules["/rules"] --> ruleId["/{id}"]
    holidays["/public-holidays"]

    classDef collection fill:#ffffff,stroke:#0f7b66,stroke-width:2px,color:#0f7b66
    classDef item fill:#ffffff,stroke:#2f7ed8,stroke-width:2px,color:#2f7ed8
    classDef sub fill:#ffffff,stroke:#c88a00,stroke-width:2px,color:#111a2e

    class teams,users,projects,entries,invitations,administrations,participations,statusTypes,rules,holidays collection
    class teamId,userId,projectId,entryId,invitationId,administrationId,participationId,statusTypeId,ruleId item
    class teamMembers,teamAdmins,teamProjects,teamStatusTypes,teamRules,teamEntries,teamPlanning,teamCounters,teamStatistics,userEntries,userCounters,userStatistics,projectParticipants,validation,acceptance sub
```

Green: collection. Blue: one item. Yellow: exists only through its parent. 2 levels at most.

### Resource → URI

| Resource | List / create | Read / update / delete |
| --- | --- | --- |
| User | `/teams/{id}/members` | `/users/{id}`, `/users/me` |
| Invitation | `/invitations` | `/invitations/{id}` |
| Team | `/teams` | `/teams/{id}` |
| Administration | `/teams/{id}/admins` | `/administrations/{id}` |
| Project | `/teams/{id}/projects` | `/projects/{id}` |
| Participation | `/projects/{id}/participants` | `/participations/{id}` |
| Status type | `/teams/{id}/status-types` | `/status-types/{id}` |
| Entry | `/users/{id}/entries` (one person), `/teams/{id}/entries` (whole team) | `/entries/{id}` |
| Validation | `/entries/{id}/validation` | read only |
| Public holiday | `/public-holidays` | read only |
| Rule | `/teams/{id}/rules` | `/rules/{id}` |
| Counter | `/users/{id}/counters`, `/teams/{id}/counters` | read only |
| Planning | `/teams/{id}/planning` | read only |
| Statistics | `/users/{id}/statistics`, `/teams/{id}/statistics` | read only |

### Query parameters

All paginated collections also accept `page` and `pageSize` (max 100), and `sort` (`-` prefix for descending).

| URI | Filters | Sort on |
| --- | --- | --- |
| `/invitations` | `status` (`pending` / `accepted` / `expired`) | `sentAt` |
| `/teams` | — | `name` |
| `/teams/{id}/members` | `employmentType` (`internal` / `contractor`), `projectId` | `lastName` |
| `/teams/{id}/admins` | — | — |
| `/teams/{id}/projects` | — | `name` |
| `/projects/{id}/participants` | — | `lastName` |
| `/teams/{id}/status-types` | `active` (`true` / `false`) | `label` |
| `/users/{id}/entries` | `from`, `to` (dates), `statusTypeId` | `date` |
| `/teams/{id}/entries` | `from`, `to`, `userId`, `projectId`, `statusTypeId`, `approvalStatus` (`approved` / `pending`) | `date` |
| `/teams/{id}/rules` | `active` | `label` |
| `/teams/{id}/planning` | `year` (required), `projectId`, `userId` | `lastName` |
| `/users/{id}/counters` | `year`, `month` | — |
| `/teams/{id}/counters` | `year`, `month`, `ruleId`, `userId`, `exceeded` | — |
| `/users/{id}/statistics` | `year` (required), `month` | — |
| `/teams/{id}/statistics` | `year` (required), `month`, `projectId` | — |
| `/public-holidays` | `year` (required) | — |

Example: `GET /teams/team_a1/entries?from=2027-03-01&to=2027-03-31&approvalStatus=pending&sort=-date&page=1&pageSize=50`

### URI choices

- Under a parent, we list and create. An existing item is read, updated or deleted at its own root (`/entries/{id}`), so we never go deeper than 2 levels.
- An entry belongs to a person, so it is created under `/users/{id}/entries`. An admin recording an entry for a member uses the same path; `/users/me/entries` is for the signed-in person.
- `/teams/{id}/entries` is the admin's view of all team entries, e.g. those waiting for approval (`?approvalStatus=pending`).
- Team members are users: they are created under `/teams/{id}/members`, then read at `/users/{id}`.
- `validation`, `acceptance` and `planning` are singular: there is only one per parent.
- `/users/me` is an alias for the signed-in user.

---

## 3. Step 3: endpoint table

### Conventions

| Topic | Convention |
| --- | --- |
| Format | JSON, `camelCase` properties, `kebab-case` paths |
| Authentication | Every endpoint requires a signed-in user (`401 /problems/unauthenticated`), except invitation acceptance, which uses the invitation token |
| Authorization | Acting outside one's team or role returns `403 /problems/forbidden` |
| Pagination | `?page=1&pageSize=20`, `pageSize` max **100**. Lists return `items`, `page`, `pageSize`, `totalItems`, `totalPages` |
| Sorting | `?sort=lastName` ascending, `?sort=-date` descending |
| Dates | Calendar days as ISO 8601 dates (`2027-03-15`, Europe/Paris calendar). Timestamps as ISO 8601 with offset (`2027-03-15T09:30:00+01:00`) |
| IDs | Opaque strings (UUID). No database column is exposed as is |
| Errors | `application/problem+json` with `type`, `title`, `status`, `detail` |
| Body errors | Malformed JSON: `400 /problems/malformed-body`. Missing or invalid field: `422 /problems/invalid-body` |
| Filter errors | Unknown or invalid query parameter, `pageSize` above 100: `422 /problems/invalid-filter` |

Who: **anyone** = any signed-in user, **member** = member of the team concerned, **self** = the user themselves, **admin** = admin of the team concerned, **super-admin**, **invitee** = holder of the invitation token.

### Invitations

| # | Method | Path | Who | Query parameters | Request body | Success | Expected errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `GET` | `/invitations` | super-admin | `status` · `sort` (default `-sentAt`) · `page` · `pageSize` | none | `200` paginated list | `422` invalid-filter |
| 2 | `POST` | `/invitations` | super-admin | — | `email` | `201` + `Location` | `422` invalid-body · `409` email-already-used · `409` invitation-already-pending |
| 3 | `GET` | `/invitations/{id}` | super-admin, invitee | — | none | `200` invitation | `404` not-found |
| 4 | `DELETE` | `/invitations/{id}` | super-admin | — | none | `204` | `404` not-found · `409` invitation-not-pending |
| 5 | `POST` | `/invitations/{id}/acceptance` | invitee | — | `firstName`, `lastName`, `employmentType`, `teamName` | `201` + `Location` | `404` not-found · `409` invitation-not-pending · `410` invitation-expired · `422` invalid-body |

### Users and members

| # | Method | Path | Who | Query parameters | Request body | Success | Expected errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 6 | `GET` | `/users/me` | anyone | — | none | `200` user | — |
| 7 | `GET` | `/users/{id}` | self, member, admin | — | none | `200` user | `404` not-found |
| 8 | `PATCH` | `/users/{id}` | self (names), admin (all fields) | — | `firstName`, `lastName`, `employmentType` (all optional) | `200` user | `404` not-found · `422` invalid-body |
| 9 | `DELETE` | `/users/{id}` | admin | — | none | `204` | `404` not-found · `409` last-admin |
| 10 | `GET` | `/teams/{id}/members` | member | `employmentType` · `projectId` · `sort` (default `lastName`) · `page` · `pageSize` | none | `200` paginated list | `404` not-found · `422` invalid-filter |
| 11 | `POST` | `/teams/{id}/members` | admin | — | `firstName`, `lastName`, `email`, `employmentType` | `201` + `Location: /users/{id}` | `404` not-found · `409` email-already-used · `422` invalid-body |

### Teams and administrations

| # | Method | Path | Who | Query parameters | Request body | Success | Expected errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 12 | `GET` | `/teams` | anyone (own team and managed teams), super-admin (all) | `sort` (default `name`) · `page` · `pageSize` | none | `200` paginated list | `422` invalid-filter |
| 13 | `POST` | `/teams` | admin of at least one team | — | `name` | `201` + `Location` | `422` invalid-body · `409` team-name-taken |
| 14 | `GET` | `/teams/{id}` | member, admin | — | none | `200` team | `404` not-found |
| 15 | `PATCH` | `/teams/{id}` | admin | — | `name` | `200` team | `404` not-found · `409` team-name-taken · `422` invalid-body |
| 16 | `DELETE` | `/teams/{id}` | admin | — | none | `204` | `404` not-found · `409` team-not-empty |
| 17 | `GET` | `/teams/{id}/admins` | member, admin | `page` · `pageSize` | none | `200` paginated list | `404` not-found · `422` invalid-filter |
| 18 | `POST` | `/teams/{id}/admins` | admin | — | `userId` | `201` + `Location: /administrations/{id}` | `404` not-found · `409` already-admin · `422` invalid-body |
| 19 | `DELETE` | `/administrations/{id}` | admin | — | none | `204` | `404` not-found · `409` last-admin |

### Projects and participations

| # | Method | Path | Who | Query parameters | Request body | Success | Expected errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | `GET` | `/teams/{id}/projects` | member | `sort` (default `name`) · `page` · `pageSize` | none | `200` paginated list | `404` not-found · `422` invalid-filter |
| 21 | `POST` | `/teams/{id}/projects` | admin | — | `name` | `201` + `Location` | `404` not-found · `409` project-name-taken · `422` invalid-body |
| 22 | `GET` | `/projects/{id}` | member | — | none | `200` project | `404` not-found |
| 23 | `PATCH` | `/projects/{id}` | admin | — | `name` | `200` project | `404` not-found · `409` project-name-taken · `422` invalid-body |
| 24 | `DELETE` | `/projects/{id}` | admin | — | none | `204` | `404` not-found |
| 25 | `GET` | `/projects/{id}/participants` | member | `sort` (default `lastName`) · `page` · `pageSize` | none | `200` paginated list | `404` not-found · `422` invalid-filter |
| 26 | `POST` | `/projects/{id}/participants` | admin | — | `userId` | `201` + `Location: /participations/{id}` | `404` not-found · `409` already-participant · `422` user-not-in-team |
| 27 | `DELETE` | `/participations/{id}` | admin | — | none | `204` | `404` not-found |

### Status types

| # | Method | Path | Who | Query parameters | Request body | Success | Expected errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 28 | `GET` | `/teams/{id}/status-types` | member | `active` · `sort` (default `label`) · `page` · `pageSize` | none | `200` paginated list | `404` not-found · `422` invalid-filter |
| 29 | `POST` | `/teams/{id}/status-types` | admin | — | `label`, `worked`, `onsite`, `onCall`, `decountOnQuota`, `requiresApproval` | `201` + `Location` | `404` not-found · `409` status-type-label-taken · `422` invalid-flag-combination |
| 30 | `GET` | `/status-types/{id}` | member | — | none | `200` status type | `404` not-found |
| 31 | `PATCH` | `/status-types/{id}` | admin | — | any of the creation fields, `active` | `200` status type | `404` not-found · `409` status-type-label-taken · `422` invalid-flag-combination |

### Entries and validations

| # | Method | Path | Who | Query parameters | Request body | Success | Expected errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 32 | `GET` | `/users/{id}/entries` | self, member, admin | `from` · `to` · `statusTypeId` · `sort` (default `date`) · `page` · `pageSize` | none | `200` paginated list | `404` not-found · `422` invalid-filter |
| 33 | `POST` | `/users/{id}/entries` | self, admin | — | `statusTypeId`, `date`, `period`, `note` (optional) | `201` + `Location: /entries/{id}` | `404` not-found · `409` period-already-taken · `422` non-working-day · `422` on-call-not-full-day · `422` on-call-on-absence · `422` status-type-inactive · `422` invalid-body |
| 34 | `GET` | `/teams/{id}/entries` | member, admin | `from` · `to` · `userId` · `projectId` · `statusTypeId` · `approvalStatus` · `sort` (default `date`) · `page` · `pageSize` | none | `200` paginated list | `404` not-found · `422` invalid-filter |
| 35 | `GET` | `/entries/{id}` | self, member, admin | — | none | `200` entry | `404` not-found |
| 36 | `PATCH` | `/entries/{id}` | author, admin | — | `statusTypeId`, `date`, `period`, `note` (all optional) | `200` entry | `404` not-found · `409` period-already-taken · `422` non-working-day · `422` on-call-not-full-day · `422` on-call-on-absence · `422` status-type-inactive |
| 37 | `DELETE` | `/entries/{id}` | author, admin | — | none | `204` | `404` not-found |
| 38 | `POST` | `/entries/{id}/validation` | admin | — | `decision` (`approved` / `rejected`), `reason` (optional) | approved: `201` + `Location` · rejected: `204`, the entry is deleted | `404` not-found · `409` entry-not-pending · `422` invalid-body |
| 39 | `GET` | `/entries/{id}/validation` | author, admin | — | none | `200` validation | `404` not-found |

### Rules

| # | Method | Path | Who | Query parameters | Request body | Success | Expected errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 40 | `GET` | `/teams/{id}/rules` | member | `active` · `sort` (default `label`) · `page` · `pageSize` | none | `200` paginated list | `404` not-found · `422` invalid-filter |
| 41 | `POST` | `/teams/{id}/rules` | admin | — | `label`, `counts` (`remoteDays` / `workedDays` / `onCallDays`), `period` (`month` / `year`), `limit`, `target` (`team` / `project` + `projectId` / `employmentType` + value), `active` | `201` + `Location` | `404` not-found · `422` project-not-in-team · `422` invalid-body |
| 42 | `GET` | `/rules/{id}` | member | — | none | `200` rule | `404` not-found |
| 43 | `PATCH` | `/rules/{id}` | admin | — | any of the creation fields | `200` rule | `404` not-found · `422` project-not-in-team · `422` invalid-body |
| 44 | `DELETE` | `/rules/{id}` | admin | — | none | `204` | `404` not-found |

### Computed views

| # | Method | Path | Who | Query parameters | Request body | Success | Expected errors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 45 | `GET` | `/teams/{id}/planning` | member | `year` (required) · `projectId` · `userId` · `page` · `pageSize` · `sort` (default `lastName`) | none | `200` planning | `404` not-found · `422` invalid-filter |
| 46 | `GET` | `/users/{id}/counters` | self, admin | `year` · `month` | none | `200` list | `404` not-found · `422` invalid-filter |
| 47 | `GET` | `/teams/{id}/counters` | admin | `year` · `month` · `ruleId` · `userId` · `exceeded` · `page` · `pageSize` | none | `200` paginated list | `404` not-found · `422` invalid-filter |
| 48 | `GET` | `/users/{id}/statistics` | self, admin | `year` (required) · `month` | none | `200` statistics | `404` not-found · `422` invalid-filter |
| 49 | `GET` | `/teams/{id}/statistics` | admin | `year` (required) · `month` · `projectId` | none | `200` statistics | `404` not-found · `422` invalid-filter |
| 50 | `GET` | `/public-holidays` | anyone | `year` (required) | none | `200` list (11 items, not paginated) | `422` invalid-filter |

### Endpoint choices

- **Business actions are resources.** Approving an entry is `POST /entries/{id}/validation`, accepting an invitation is `POST /invitations/{id}/acceptance`. No `PATCH` on `approvalStatus`: the field is read only.
- **A rejected entry is deleted**, as decided: the rejection answers `204` and nothing is stored.
- **Exceeding a quota never blocks.** Creating or updating an entry answers `201` / `200` with a `quotaWarnings` list that the frontend shows as a marker.
- **`period`** is `morning`, `afternoon` or `fullDay`. A full day counts as two half-days. On-call must be `fullDay`.
- **Status types are deactivated, not deleted** (`PATCH active: false`), so past entries keep their type. `active` is a configuration switch, not a workflow status.
- **Retries:** `GET`, `PATCH` and `DELETE` are safe to retry. A retried `POST /users/{id}/entries` gets `409 period-already-taken` instead of creating a duplicate.
- **Computed views are `GET` only.** `public-holidays` has at most 11 items per year, so it is not paginated; counters of one user are bounded by the team's rules.

---

## 4. Response examples

Shared shapes are shown once; each line then gives its own example.

**Paginated list** (lines 1, 10, 12, 17, 20, 25, 28, 32, 34, 40, 47):

```json
{
  "items": [ "…one representation per item…" ],
  "page": 1,
  "pageSize": 20,
  "totalItems": 42,
  "totalPages": 3
}
```

**No body**: lines 4, 9, 16, 19, 24, 27, 37, 44, and 38 when rejected (`204`).

**#1 `GET /invitations`**

```json
{
  "items": [
    { "id": "inv_7c1e", "email": "alex.martin@example.com", "status": "pending", "sentAt": "2027-01-11T10:02:00+01:00", "expiresAt": "2027-01-18T10:02:00+01:00" }
  ],
  "page": 1, "pageSize": 20, "totalItems": 1, "totalPages": 1
}
```

**#2 `POST /invitations`** → `201`, `Location: /invitations/inv_7c1e` · **#3 `GET /invitations/{id}`** → `200`

```json
{ "id": "inv_7c1e", "email": "alex.martin@example.com", "status": "pending", "sentAt": "2027-01-11T10:02:00+01:00", "expiresAt": "2027-01-18T10:02:00+01:00" }
```

**#5 `POST /invitations/{id}/acceptance`** → `201`, `Location: /invitations/inv_7c1e/acceptance`

```json
{ "invitationId": "inv_7c1e", "acceptedAt": "2027-01-12T08:45:00+01:00", "userId": "usr_51ab", "teamId": "team_a1" }
```

**#6 `GET /users/me`** · **#7 `GET /users/{id}`** · **#8 `PATCH /users/{id}`** · **#11 `POST /teams/{id}/members`** (`201`, `Location: /users/usr_51ab`)

```json
{
  "id": "usr_51ab",
  "firstName": "Alex",
  "lastName": "Martin",
  "email": "alex.martin@example.com",
  "employmentType": "internal",
  "teamId": "team_a1",
  "managedTeamIds": ["team_a1", "team_b2"],
  "projectIds": ["prj_back"],
  "superAdmin": false
}
```

**#10 `GET /teams/{id}/members?projectId=prj_back`**

```json
{
  "items": [
    { "id": "usr_51ab", "firstName": "Alex", "lastName": "Martin", "employmentType": "internal", "projectIds": ["prj_back"] },
    { "id": "usr_88cd", "firstName": "Sam", "lastName": "Petit", "employmentType": "contractor", "projectIds": ["prj_back"] }
  ],
  "page": 1, "pageSize": 20, "totalItems": 2, "totalPages": 1
}
```

**#12 `GET /teams`** (items) · **#13 `POST /teams`** (`201`, `Location: /teams/team_a1`) · **#14 `GET /teams/{id}`** · **#15 `PATCH /teams/{id}`**

```json
{ "id": "team_a1", "name": "Team A", "memberCount": 12, "createdAt": "2027-01-12T08:45:00+01:00" }
```

**#17 `GET /teams/{id}/admins`** (items) · **#18 `POST /teams/{id}/admins`** (`201`, `Location: /administrations/adm_3f`)

```json
{ "id": "adm_3f", "teamId": "team_a1", "userId": "usr_51ab", "since": "2027-01-12" }
```

**#20 `GET /teams/{id}/projects`** (items) · **#21 `POST /teams/{id}/projects`** (`201`, `Location: /projects/prj_back`) · **#22 `GET /projects/{id}`** · **#23 `PATCH /projects/{id}`**

```json
{ "id": "prj_back", "teamId": "team_a1", "name": "Backend", "participantCount": 5 }
```

**#25 `GET /projects/{id}/participants`** (items) · **#26 `POST /projects/{id}/participants`** (`201`, `Location: /participations/par_19`)

```json
{ "id": "par_19", "projectId": "prj_back", "userId": "usr_88cd", "since": "2027-02-01" }
```

**#28 `GET /teams/{id}/status-types`** (items) · **#29 `POST /teams/{id}/status-types`** (`201`, `Location: /status-types/st_remote`) · **#30 `GET /status-types/{id}`** · **#31 `PATCH /status-types/{id}`**

```json
{
  "id": "st_remote",
  "teamId": "team_a1",
  "label": "Remote work",
  "worked": true,
  "onsite": false,
  "onCall": false,
  "decountOnQuota": true,
  "requiresApproval": false,
  "active": true
}
```

**#32 `GET /users/{id}/entries`** · **#34 `GET /teams/{id}/entries`** (items) · **#35 `GET /entries/{id}`**

```json
{
  "id": "ent_904",
  "userId": "usr_51ab",
  "statusType": { "id": "st_leave", "label": "Paid leave" },
  "date": "2027-03-15",
  "period": "fullDay",
  "note": "Child is sick",
  "approvalStatus": "pending",
  "createdAt": "2027-03-14T18:20:00+01:00"
}
```

**#33 `POST /users/{id}/entries`** → `201`, `Location: /entries/ent_905` · **#36 `PATCH /entries/{id}`** → `200`

```json
{
  "id": "ent_905",
  "userId": "usr_51ab",
  "statusType": { "id": "st_remote", "label": "Remote work" },
  "date": "2027-03-16",
  "period": "morning",
  "note": null,
  "approvalStatus": "approved",
  "createdAt": "2027-03-14T18:22:00+01:00",
  "quotaWarnings": [
    { "ruleId": "rul_tt_month", "label": "Remote work per month", "used": 8.5, "limit": 8 }
  ]
}
```

**#38 `POST /entries/{id}/validation`** (approved: `201`, `Location: /entries/ent_904/validation`) · **#39 `GET /entries/{id}/validation`**

```json
{ "entryId": "ent_904", "decision": "approved", "reason": null, "decidedBy": "usr_51ab", "decidedAt": "2027-03-15T09:05:00+01:00" }
```

**#40 `GET /teams/{id}/rules`** (items) · **#41 `POST /teams/{id}/rules`** (`201`, `Location: /rules/rul_tt_month`) · **#42 `GET /rules/{id}`** · **#43 `PATCH /rules/{id}`**

```json
{
  "id": "rul_tt_month",
  "teamId": "team_a1",
  "label": "Remote work per month",
  "counts": "remoteDays",
  "period": "month",
  "limit": 8,
  "target": { "type": "employmentType", "employmentType": "internal" },
  "active": true
}
```

**#45 `GET /teams/{id}/planning?year=2027`**

```json
{
  "teamId": "team_a1",
  "year": 2027,
  "nonWorkingDays": [
    { "date": "2027-01-01", "reason": "publicHoliday", "label": "New Year's Day" },
    { "date": "2027-01-02", "reason": "weekend" }
  ],
  "members": [
    {
      "userId": "usr_51ab",
      "firstName": "Alex",
      "lastName": "Martin",
      "entries": [
        { "entryId": "ent_904", "date": "2027-03-15", "period": "fullDay", "statusTypeId": "st_leave", "approvalStatus": "pending", "note": "Child is sick" },
        { "entryId": "ent_905", "date": "2027-03-16", "period": "morning", "statusTypeId": "st_remote", "approvalStatus": "approved", "note": null }
      ]
    }
  ],
  "page": 1, "pageSize": 20, "totalItems": 12, "totalPages": 1
}
```

Days without an entry are not listed: they mean "on site".

**#46 `GET /users/{id}/counters?year=2027&month=3`** · **#47 `GET /teams/{id}/counters`** (same items, paginated)

```json
{
  "items": [
    { "userId": "usr_51ab", "ruleId": "rul_tt_month", "label": "Remote work per month", "periodStart": "2027-03-01", "periodEnd": "2027-03-31", "used": 8.5, "limit": 8, "exceeded": true }
  ]
}
```

**#48 `GET /users/{id}/statistics?year=2027&month=3`** · **#49 `GET /teams/{id}/statistics`** (same shape, `teamId` instead of `userId`)

```json
{
  "userId": "usr_51ab",
  "periodStart": "2027-03-01",
  "periodEnd": "2027-03-31",
  "workingDays": 22,
  "onsiteDays": 12.5,
  "onsiteRate": 0.57,
  "remoteDays": 8.5,
  "absenceDays": 1,
  "onCallDays": 2
}
```

**#50 `GET /public-holidays?year=2027`**

```json
{
  "year": 2027,
  "items": [
    { "date": "2027-01-01", "label": "New Year's Day" },
    { "date": "2027-03-29", "label": "Easter Monday" },
    { "date": "2027-05-06", "label": "Ascension Day" }
  ]
}
```

**Error example**: `POST /users/usr_51ab/entries` on a Saturday with a remote work type

```json
{
  "type": "/problems/non-working-day",
  "title": "Non-working day",
  "status": 422,
  "detail": "2027-03-20 is a weekend. Only on-call entries can be recorded on non-working days.",
  "instance": "/users/usr_51ab/entries"
}
```

---

## 5. Problem types

| Status | `type` | When |
| --- | --- | --- |
| 400 | `/problems/malformed-body` | The body is not valid JSON |
| 401 | `/problems/unauthenticated` | No valid session or invitation token |
| 403 | `/problems/forbidden` | The user acts outside their team or role |
| 404 | `/problems/not-found` | The resource does not exist or is not visible to the user |
| 409 | `/problems/email-already-used` | A user already has this email |
| 409 | `/problems/invitation-already-pending` | A pending invitation already exists for this email |
| 409 | `/problems/invitation-not-pending` | The invitation was already accepted or cancelled |
| 410 | `/problems/invitation-expired` | The invitation expired |
| 409 | `/problems/last-admin` | Removing this admin would leave the team without one |
| 409 | `/problems/already-admin` | The user already manages this team |
| 409 | `/problems/team-name-taken` | Another team has this name |
| 409 | `/problems/team-not-empty` | The team still has members |
| 409 | `/problems/project-name-taken` | Another project of the team has this name |
| 409 | `/problems/already-participant` | The user already takes part in this project |
| 422 | `/problems/user-not-in-team` | The user is not a member of the project's team |
| 409 | `/problems/status-type-label-taken` | Another status type of the team has this label |
| 422 | `/problems/invalid-flag-combination` | e.g. `onsite` or `onCall` true while `worked` is false |
| 409 | `/problems/period-already-taken` | The half-day already has a main entry (or an on-call entry) |
| 422 | `/problems/non-working-day` | Main entry on a weekend or a public holiday |
| 422 | `/problems/on-call-not-full-day` | On-call entry with `period` other than `fullDay` |
| 422 | `/problems/on-call-on-absence` | On-call on a day that is entirely non-worked |
| 422 | `/problems/status-type-inactive` | The status type is deactivated, or belongs to another team |
| 409 | `/problems/entry-not-pending` | The entry does not need approval or was already approved |
| 422 | `/problems/project-not-in-team` | The rule targets a project of another team |
| 422 | `/problems/invalid-body` | A required field is missing or a value is invalid |
| 422 | `/problems/invalid-filter` | Invalid query parameter, or `pageSize` above 100 |

---

## 6. Review grid

| # | I check that… | Yes / no |
| --- | --- | --- |
| 1 | paths are **plural nouns**, lowercase, no verb or extension | Yes. Singular singletons (`validation`, `acceptance`, `planning`) are justified: one per parent |
| 2 | sub-resources have **2 levels at most** and a real parent-child link | Yes |
| 3 | business actions are **resources** (no `/cancelX`, no `PATCH` on a status) | Yes: `validation`, `acceptance`; `approvalStatus` is read only |
| 4 | each **method** matches its effect (GET changes nothing; is a retry safe?) | Yes, see "Retries" |
| 5 | each success has the **right status**: 201 + `Location` on creation, 204 without body | Yes |
| 6 | each line lists its **errors** (400, 404, 409, 422…) with a problem details `type` | Yes |
| 7 | each collection has **pagination** (with a max size), filters and useful sorting | Yes, `pageSize` ≤ 100. Exception: `public-holidays` (≤ 11 items) |
| 8 | representations are **not the tables**: no internal column exposed | Yes: opaque IDs, nested `statusType`, computed fields (`memberCount`, `quotaWarnings`) |
| 9 | **ISO 8601** dates with time zone, amounts as integers, **one** naming convention | Yes: dates and offset timestamps, `camelCase` JSON, `kebab-case` paths. No amounts |
