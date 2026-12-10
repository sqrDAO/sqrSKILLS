---
name: luma-calendar
version: 0.2.0
description: |
  Manage Luma events and guests via the Luma public API. Use this skill whenever
  the user asks to list, create, or view Luma events; check who registered for an
  event; add a guest or attendee to a Luma event; or get calendar information.
  Trigger phrases: "list my Luma events", "create a Luma event", "who registered
  for my event", "add guest to Luma", "get my Luma calendar", "show Luma attendees",
  "how many people signed up for", "invite someone to my Luma event".
  Requires LUMA_API_KEY environment variable.
allowed-tools:
  - Bash(python3 *)
metadata:
  nanobot:
    always: true
---

# Luma Calendar

Manage Luma events and guests using the [Luma public API](https://docs.luma.com/reference). Requires a `LUMA_API_KEY` environment variable — get yours from your Luma calendar or organization settings.

## When to Use

Use this skill whenever the user wants to:
- View their Luma calendar or upcoming events
- Create a new Luma event
- Check who has registered for an event
- Add guests to an event
- Look up details of a specific event

## Usage

```bash
python3 "$SKILL_DIR/scripts/luma_calendar.py" <subcommand> [options]
```

`$SKILL_DIR` means this skill's installed directory. If your agent does not set it automatically, replace it with the path to this `luma-calendar` directory before running the command.

### Subcommands

| Subcommand | Description |
|---|---|
| `get-self` | Verify the API key: its scope, the calendar it acts on, and the user it acts as |
| `get-calendar` | Get calendar details (name, slug, description) |
| `list-events` | List events on the calendar |
| `get-event` | Get full details of a specific event |
| `create-event` | Create a new event |
| `get-guests` | List registered guests for an event |
| `add-guests` | Add one or more guests to an event |

### Examples

```bash
# Verify your API key
python3 "$SKILL_DIR/scripts/luma_calendar.py" get-self

# List upcoming events
python3 "$SKILL_DIR/scripts/luma_calendar.py" list-events

# List events after a specific date
python3 "$SKILL_DIR/scripts/luma_calendar.py" list-events --after 2026-06-01T00:00:00Z

# Get details for a specific event
python3 "$SKILL_DIR/scripts/luma_calendar.py" get-event --api-id evt-abc123

# Create an event
python3 "$SKILL_DIR/scripts/luma_calendar.py" create-event \
  --name "Builder Night Hanoi" \
  --start-at "2026-07-10T18:00:00Z" \
  --end-at "2026-07-10T21:00:00Z" \
  --timezone "Asia/Ho_Chi_Minh" \
  --description "Monthly builder meetup in Hanoi."

# List guests for an event
python3 "$SKILL_DIR/scripts/luma_calendar.py" get-guests --event-api-id evt-abc123

# Add guests to an event
python3 "$SKILL_DIR/scripts/luma_calendar.py" add-guests \
  --event-api-id evt-abc123 \
  --guests '[{"email":"alice@example.com","name":"Alice"},{"email":"bob@example.com","name":"Bob"}]'
```

### Parameters: `list-events`

| Flag | Description |
|---|---|
| `--after` | ISO 8601 datetime — only return events starting after this time |
| `--before` | ISO 8601 datetime — only return events starting before this time |
| `--pagination-cursor` | Cursor string from a previous response for the next page |

### Parameters: `create-event`

| Flag | Required | Description |
|---|---|---|
| `--name` | Yes | Event name |
| `--start-at` | Yes | Start time (ISO 8601, e.g. `2026-06-01T10:00:00Z`) |
| `--end-at` | No | End time (ISO 8601) |
| `--timezone` | Yes | IANA timezone name (e.g. `Asia/Ho_Chi_Minh`, `America/New_York`) |
| `--description` | No | Event description in Markdown (sent as `description_md`) |
| `--geo-address-json` | No | Venue as a JSON object, one of: `{"type":"manual","address":"123 Main St, Hanoi, VN"}`, `{"type":"google","place_id":"<Google Places ID>"}`, or `{"type":"lookup","query":"<text to search on Google Maps>"}` |
| `--url` | No | Custom URL slug for the event page (3-50 characters). Creation fails if the slug is taken |

### Parameters: `get-guests` / `add-guests`

| Flag | Required | Description |
|---|---|---|
| `--event-api-id` | Yes | The event's API ID (e.g. `evt-abc123`) |
| `--guests` | Yes (`add-guests` only) | JSON array of `{"email":"...","name":"..."}` objects |
| `--pagination-cursor` | No | Cursor for next page of results (`get-guests` only) |

## Output

All subcommands print a JSON object to stdout. Key fields:

- `get-self`: returns the key's `id`, `name`, `masked_key`, `scope` (`{"type":"calendar","calendar":{...}}` or `{"type":"organization","organization":{...}}`), `calendar` (the calendar this request acts on), and `acting_user`
- `get-calendar` / `get-event`: returns the object directly with fields like `id` and `name` (events also carry `start_at`, `end_at`, `timezone`, `url`)
- `list-events`: returns `{"entries": [...], "has_more": bool, "next_cursor": "..."}`
- `get-guests`: returns `{"entries": [...], "has_more": bool, "next_cursor": "..."}`
- `create-event`: returns `{"id": "evt-..."}`. Call `get-event --api-id <id>` for the event URL and details
- `add-guests`: returns the updated resource

Read an event's ID from `id`. Luma has deprecated `api_id` in favor of `id`; the script copies `api_id` into `id` when an older response carries only `api_id`, so `id` is always the field to read.

On HTTP, transport, credential, or decoding error, prints a structured JSON error and exits with code 1.

## Prerequisites

`LUMA_API_KEY` must be set as an environment variable. A key is either a calendar key (a personal or team calendar) or an organization key (every calendar in the organization). Run `get-self` to see which one you have and which calendar it acts on.

Events created with a team calendar or organization key have no host, so nobody is notified about registrations (guests still get their confirmations). Tell the user to add a host in Luma (or via Luma's `/v1/events/hosts/add` endpoint) when that matters.
