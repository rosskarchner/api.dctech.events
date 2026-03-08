# CDK Wiki-like Events API — Implementation Plan

## Overview

Greenfield CDK v2 (TypeScript) project with Python Lambda functions, API Gateway HTTP v2, DynamoDB single-table, and JWT auth from an existing Cognito User Pool.

**Project root:** `/home/theross/projects/api.dctech.events`

---

## Domain Model

### Entities

| Entity | Purpose |
|---|---|
| **Week** | ISO-week page (e.g. `2026-W10`). Never written to the database unless explicitly needed. `GET /weeks/{weekId}` returns a **synthetic response** (computed startDate/endDate, empty events list) if no record exists — no write occurs. |
| **Event** | A single event on a Week page. Belongs to a Week (by date), optionally to a Group and/or Category. |
| **Group** | A named group of events. Can have an optional iCal feed URL — events imported from the feed are source-locked. |
| **Category** | A label that groups and events can belong to. |

### Source-Locked Fields

When `sourceLocked: true` on an Event, the following fields are **immutable** (locked at import time):
- `date`
- `time`
- `url`
- `groupId`

Users may still edit: `name`, `description`, `categoryId`.

---

## DynamoDB — Single-Table Design

**Table name:** `WikiEventsTable`

| Entity | PK | SK | Notes |
|---|---|---|---|
| Week | `WEEK#2026-W10` | `METADATA` | startDate, endDate, title |
| Event | `EVENT#<uuid>` | `METADATA` | All event fields |
| Event version | `EVENT#<uuid>` | `VERSION#<ISO_ts>#<editorSub>` | Full snapshot per edit |
| Group | `GROUP#<uuid>` | `METADATA` | name, description, categoryId, icalFeedUrl? |
| Category | `CATEGORY#<uuid>` | `METADATA` | name, description |
| Edit log | `EDITLOG#<editorSub>` | `<ISO_ts>#<entityId>` | Per-user edit history (queryable without GSI) |
| Edit log | `EDITLOG#<editorSub>` | `<ISO_ts>#<entityId>` | Also projected into GSI5 for site-wide history |

### GSIs

| GSI | PK attr | SK attr | Use case |
|---|---|---|---|
| **GSI1** `ByTypeAndDate` | `entityType` ("EVENT") | `startDateTime` (ISO 8601) | All upcoming events, sorted by date/time |
| **GSI2** `ByWeek` | `weekId` (e.g. `2026-W10`) | `startDateTime` | Events in a specific week |
| **GSI3** `ByGroup` | `groupId` | `startDateTime` | Events for a group |
| **GSI4** `ByCategory` | `categoryId` | `startDateTime` | Events (and groups) by category |
| **GSI5** `SiteEditLog` | `editLogPartition` ("EDITLOG") | `<ISO_ts>#<editorSub>#<entityId>` | Site-wide edit history, chronological |

**Edit log pattern:** Every entity write (create/update/rollback/duplicate-change) writes an `EDITLOG#<editorSub>` item. Per-user history is a direct table query on that PK; site-wide history uses GSI5.

---

## CDK Structure

```
bin/
  app.ts                    Entry point

lib/
  wiki-api-stack.ts         Main stack (composes constructs)
  constructs/
    table.ts                DynamoDB table + all GSIs
    api.ts                  HttpApi + Cognito JWT authorizer + all routes

lambda/
  shared/
    dynamo.py               DynamoDB client + helpers (get_table, put_item, etc.)
    auth.py                 Extract sub/email from JWT claims in event context
    ids.py                  UUID generation helpers

  events/
    create.py               POST /weeks/{weekId}/events
    update.py               PUT /events/{eventId}  ← enforces source-lock + writes VERSION snapshot
    delete.py               DELETE /events/{eventId}
    get.py                  GET /events/{eventId}
    list_by_week.py         GET /weeks/{weekId}/events  (GSI2, excludes isDuplicate)
    list_upcoming.py        GET /events/upcoming  (GSI1, ?after=ISO&limit=N, excludes isDuplicate)
    list_by_group.py        GET /groups/{groupId}/events  (GSI3, excludes isDuplicate)
    list_history.py         GET /events/{eventId}/history
    rollback.py             POST /events/{eventId}/rollback  ← restores VERSION snapshot
    mark_duplicate.py       POST /events/{eventId}/duplicate
    unmark_duplicate.py     DELETE /events/{eventId}/duplicate
    list_duplicates.py      GET /events/{eventId}/duplicates

  weeks/
    get.py                  GET /weeks/{weekId}  (returns synthetic week if no DynamoDB record; never writes)
    list.py                 GET /weeks  (paginated scan/query)

  groups/
    create.py               POST /groups
    update.py               PUT /groups/{groupId}
    delete.py               DELETE /groups/{groupId}
    get.py                  GET /groups/{groupId}
    list.py                 GET /groups  (?categoryId= filter via GSI4)

  categories/
    create.py               POST /categories
    update.py               PUT /categories/{categoryId}
    delete.py               DELETE /categories/{categoryId}
    list.py                 GET /categories

  history/
    list_site.py            GET /history  (GSI5 site-wide; ?userId= for per-user)
```

---

## API Routes (all JWT-authenticated via Cognito pool `us-east-1_8Ay4dTt8j`)

### Weeks
| Method | Path | Handler |
|---|---|---|
| GET | `/weeks` | `weeks/list.py` |
| GET | `/weeks/{weekId}` | `weeks/get.py` (synthetic if no DB record) |

### Events
| Method | Path | Handler |
|---|---|---|
| GET | `/weeks/{weekId}/events` | `events/list_by_week.py` |
| POST | `/weeks/{weekId}/events` | `events/create.py` |
| GET | `/events/upcoming` | `events/list_upcoming.py` |
| GET | `/events/{eventId}` | `events/get.py` |
| PUT | `/events/{eventId}` | `events/update.py` |
| DELETE | `/events/{eventId}` | `events/delete.py` |

### Groups
| Method | Path | Handler |
|---|---|---|
| GET | `/groups` | `groups/list.py` |
| POST | `/groups` | `groups/create.py` |
| GET | `/groups/{groupId}` | `groups/get.py` |
| PUT | `/groups/{groupId}` | `groups/update.py` |
| DELETE | `/groups/{groupId}` | `groups/delete.py` |
| GET | `/groups/{groupId}/events` | `events/list_by_group.py` |

### Categories
| Method | Path | Handler |
|---|---|---|
| GET | `/categories` | `categories/list.py` |
| POST | `/categories` | `categories/create.py` |
| GET | `/categories/{categoryId}` | — (inline in list or separate get) |
| PUT | `/categories/{categoryId}` | `categories/update.py` |
| DELETE | `/categories/{categoryId}` | `categories/delete.py` |

### History
| Method | Path | Handler |
|---|---|---|
| GET | `/history` | `history/list_site.py` — site-wide edit log via GSI5 (`?after=ISO&limit=N`) |
| GET | `/history?userId={sub}` | Same handler, filters to per-user when `userId` param present (queries `EDITLOG#<sub>` PK directly) |

---

## Source-Lock Enforcement (update.py)

```
1. Fetch event item from DynamoDB
2. If sourceLocked == true:
   - Strip {date, time, url, groupId} from the incoming update payload
3. Merge remaining fields, bump version, write VERSION snapshot + update METADATA
4. Return updated item
```

The create path sets `sourceLocked: false` by default (or `true` if provided by a future import process).

---

## Edit History & Rollbacks

Every write to an Event also writes a **version snapshot** item in the same table:

| PK | SK | Contents |
|---|---|---|
| `EVENT#<uuid>` | `METADATA` | Current state (always up to date) |
| `EVENT#<uuid>` | `VERSION#<ISO_timestamp>#<editorSub>` | Full snapshot at time of edit |

- **List history:** Query `PK=EVENT#<uuid>`, `SK begins_with VERSION#`
- **Rollback:** Copy the chosen VERSION item back to METADATA (writes a new VERSION snapshot for the rollback action itself)
- History items are retained indefinitely (TTL can be added later)

### New routes
| Method | Path | Handler |
|---|---|---|
| GET | `/events/{eventId}/history` | `events/list_history.py` |
| POST | `/events/{eventId}/rollback` | `events/rollback.py` — body: `{versionId}` |

---

## Duplicate Event Marking

A user can mark Event A as a duplicate of Event B:
- Sets `duplicateOf: <canonicalEventId>` on the duplicate event
- Sets `isDuplicate: true` on the duplicate event

**Behaviour:**
- Default `GET /events/upcoming`, `GET /weeks/{weekId}/events`, `GET /groups/{groupId}/events` exclude items where `isDuplicate=true` (filtered in Lambda after query)
- `GET /events/{eventId}` always returns the item regardless
- `GET /events/{eventId}/duplicates` lists all events that point to this one as canonical

### New routes
| Method | Path | Handler |
|---|---|---|
| POST | `/events/{eventId}/duplicate` | `events/mark_duplicate.py` — body: `{canonicalEventId}` |
| DELETE | `/events/{eventId}/duplicate` | `events/unmark_duplicate.py` — clears duplicateOf/isDuplicate |
| GET | `/events/{eventId}/duplicates` | `events/list_duplicates.py` |

---

## Development Strategy

- **OpenAPI First:** The API will be defined in an OpenAPI 3.0 specification (`openapi.yaml`) before implementation begins. This serves as the source of truth for all routes, request/response schemas, and authentication.
- **Test-Driven Deployment:** A Python-based integration test suite will be developed alongside the OpenAPI definition. This suite will target the live deployed API endpoints.
- **Tooling:** The implementor has full access to `aws` and `cdk` CLI tools for deployment and environment management.
- **Verification:** The project is considered complete **only** when the full Python test suite passes against a live, deployed instance of the API in AWS.

---

## Tech Stack

- **CDK:** v2, TypeScript
- **Lambda:** Python 3.12, `aws-lambda-powertools` for logging/tracing
- **API Gateway:** HTTP API v2
- **Auth:** JWT Authorizer → existing Cognito User Pool `us-east-1_8Ay4dTt8j` (us-east-1)
- **DynamoDB:** Single table, on-demand billing
- **IDs:** UUID v4 for all entities
- **Testing:** Python (`pytest`), `requests`

---

## Todos (Implementation Order)

1. `openapi-spec` — Create `openapi.yaml` defining all entities, routes, and security.
2. `test-suite-init` — Scaffolding for the Python integration test suite.
3. `init-project` — `cdk init app --language typescript`, install deps, configure tsconfig.
4. `table-construct` — DynamoDB table construct with all 4 GSIs.
5. `shared-lambda-layer` — Python shared helpers (dynamo.py, auth.py, ids.py) as a Lambda Layer.
6. `api-construct` — HttpApi construct + Cognito JWT authorizer.
7. `main-stack` — Wire table, api, lambdas in `wiki-api-stack.ts`.
8. `lambda-categories` — CRUD Lambda handlers for categories.
9. `lambda-groups` — CRUD Lambda handlers for groups.
10. `lambda-weeks` — get + list Lambda handlers for weeks.
11. `lambda-events` — CRUD + upcoming + list-by-week + list-by-group handlers.
12. `routes-wire` — Attach all Lambda integrations to API routes in `api.ts`.
13. `deploy-verify` — Deploy to AWS and run the Python test suite to verify the implementation.
