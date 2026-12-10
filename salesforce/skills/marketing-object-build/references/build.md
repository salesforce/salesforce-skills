<!-- Build mode of marketing-object-build (steps 5–11). Read in full from SKILL.md step 1; its Rules apply throughout. -->
# 5. Build: setup checks

Run these before designing anything. Each failing check names what is missing.

1. **Marketing Objects feature.** The step 2 list `GET /connect/marketing/objects` returned 200. If not, stop: say marketing objects could not be checked in this org, and build nothing.
2. **Permission.** Creating a `__mo` needs the Marketing Object manage permission; there is no read for it here, so a missing one shows as a `403` on create (step 9).
3. **Source and key.** The user supplied a data source (a CSV, an API payload, or a Data 360 segment or activation) and a primary key column (email or an external id). If not, ask for both and stop.
4. **Unique name.** No `__mo` in the step 2 list has the same label or API name. If one exists, show the confirm card (below): confirm loads rows into it as a new preview; decline asks for a new name. The Marketing Objects API has no field add yet, so to add fields to an existing `__mo`, send the user to its Data Management page (the step 11 link).
   **No custom object has the name either** (the SKILL.md step 1 name reads). This applies only when the plan creates a new object: when the user chose to load into an existing `__mo` (the card above, which comes first), ignore the name reads. On a match, by label or API name, do not show the preview. Show the confirm card: `title` asks whether to create the marketing object anyway, and `description` names the custom object by its label and API name and says that this skill builds marketing objects only, so a new marketing object is a separate object and the custom object does not change. Confirm continues to the preview; decline asks for a new name. When a name read fails (any status other than 200), or the label read is not sent for a label that is not a test label (SKILL.md step 1: a character outside ASCII, `+` or `&`), do not stop, unlike the list read: say "Custom object names could not be checked." in the preview's `warningDescription`, and on the confirm card's `description` too when the card shows. An empty result shows only that this user cannot see a custom object with that name. Do not report an empty result.
5. **Org.** Read the org with the setup reads (once per session); the preview names it (step 8):
   ```
   dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
     queryParams: { "q": "SELECT Id, Name FROM Organization" })
   ```

**Confirm card.** Every yes/no in build mode, other than the preview, is this card: `title` is the question, `description` says what each button does, and both buttons send their message via `action/sendMessage`. Hydrate and call `display_widget({ resourceType: "dynamic", widgetDefinition: <hydrated> })` once, as the final output of the turn, then wait for the click.

```json
{
  "$comment": "Variable contract for renderer.confirm.json (a yes/no confirm card in build mode: the Data 360 read permission, loading into an existing object, creating a marketing object whose name a custom object already has, creating a new marketing object when a load names one that does not exist, or waiting for an object that is still being created). Substitute each key into the matching {{token}}, then call display_widget({ resourceType: 'dynamic', widgetDefinition: <hydrated template> }) once with no {{…}} left.",
  "props": {
    "title": {
      "description": "The question in one line.",
      "type": "string",
      "example": "Read the 50+ Segment from Data 360?"
    },
    "description": {
      "description": "What a confirm does and what a decline does, in one or two sentences.",
      "type": "string",
      "example": "This reads the segment's members from Data 360 and changes nothing there. Nothing is written until you approve the build preview. If you decline, attach a CSV instead."
    },
    "confirmLabel": {
      "description": "Confirm button label.",
      "type": "string",
      "example": "Read from Data 360"
    },
    "confirmMsg": {
      "description": "Message sent on confirm: names the exact action.",
      "type": "string",
      "example": "Yes, read the 50+ Segment from Data 360."
    },
    "declineLabel": {
      "description": "Decline button label.",
      "type": "string",
      "example": "Use a CSV instead"
    },
    "declineMsg": {
      "description": "Message sent on decline: names the alternative.",
      "type": "string",
      "example": "No, don't read from Data 360. I'll attach a CSV."
    }
  }
}
```
```json
{
  "renderer": {
    "componentOverrides": {
      "$": {
        "definition": "tile/widget",
        "attributes": {},
        "children": [
          {
            "definition": "tile/column",
            "attributes": {
              "gap": "md"
            },
            "children": [
              {
                "definition": "tile/text",
                "attributes": {
                  "text": "{{title}}",
                  "variant": "h3",
                  "weight": "semibold"
                }
              },
              {
                "definition": "tile/text",
                "attributes": {
                  "text": "{{description}}"
                }
              },
              {
                "definition": "tile/separator",
                "attributes": {}
              },
              {
                "definition": "tile/row",
                "attributes": {
                  "gap": "sm",
                  "align": "center",
                  "isWrapped": true
                },
                "children": [
                  {
                    "definition": "tile/button",
                    "attributes": {
                      "label": "{{confirmLabel}}",
                      "variant": "primary",
                      "actions": {
                        "click": [
                          {
                            "definition": "action/sendMessage",
                            "attributes": {
                              "content": "{{confirmMsg}}"
                            }
                          }
                        ]
                      }
                    }
                  },
                  {
                    "definition": "tile/button",
                    "attributes": {
                      "label": "{{declineLabel}}",
                      "variant": "secondary",
                      "actions": {
                        "click": [
                          {
                            "definition": "action/sendMessage",
                            "attributes": {
                              "content": "{{declineMsg}}"
                            }
                          }
                        ]
                      }
                    }
                  }
                ]
              }
            ]
          }
        ]
      }
    }
  }
}
```

# 6. Build: parse the source

- **CSV** — read the header and the first 100 rows; note the row count and the longest value per column. Keep only that summary and 3 sample rows in the conversation, never the whole file.
- **API payload** — read the top-level keys as columns.
- **Count a Data 360 source first.** This skill loads at most 2,000 rows from Data 360. Read the count with the first page, in the same turn. If it is over 2,000, discard the page, say how many rows the source has, and ask for a narrower source or a CSV export instead. Otherwise show the count in the preview and page the rest.
- **Data 360 segment** (confirm card first — see Rules). Resolve the segment and read the first member page; its `totalCount` is the member count. Then page the members, 200 at a time, increasing `offset` by 200 until a page returns fewer than 200 rows:
  ```
  dispatch(method: "POST", url: "/services/data/<apiVersion>/ssot/mcp/execute",
    body: { "toolName": "d360_segment_get", "paramsJson": "{\"segmentApiName\":\"Webinar_Attendees\"}" })
  dispatch(method: "POST", url: "/services/data/<apiVersion>/ssot/mcp/execute",
    body: { "toolName": "d360_segment_member_list", "paramsJson": "{\"segmentApiName\":\"Webinar_Attendees\",\"limit\":200,\"offset\":0,\"orderBy\":\"Id__c ASC\",\"dataspace\":\"default\"}" })
  ```
  Member rows carry membership columns only (`id` is the member's unified individual Id; `totalCount` is the member count), not profile fields. For profile columns, read the DMO with SQL.
- **Activation or DMO source** (confirm card first). Resolve an activation with `d360_activation_get` (`{"activationId":"<id>"}`), then count the source DMO with one `COUNT(*)` and read it with SQL, paging with `LIMIT 200 OFFSET <n>` until a page returns fewer than 200 rows. Poll an unfinished `d360_query_sql` with `d360_query_sql_status` (`queryId`, `waitTimeMs` 10000) at most twice, then read it with `d360_query_sql_rows`; if it is still not done, show that and ask for a CSV or API payload instead:
  ```
  dispatch(method: "POST", url: "/services/data/<apiVersion>/ssot/mcp/execute",
    body: { "toolName": "d360_query_sql", "paramsJson": "{\"input\":{\"sql\":\"SELECT COUNT(*) AS total FROM ssot__Campaign__dlm\",\"rowLimit\":1},\"dataspace\":\"default\"}" })
  dispatch(method: "POST", url: "/services/data/<apiVersion>/ssot/mcp/execute",
    body: { "toolName": "d360_query_sql", "paramsJson": "{\"input\":{\"sql\":\"SELECT ssot__Id__c, ssot__Name__c, ssot__CampaignStatus__c, ssot__CampaignStartDate__c FROM ssot__Campaign__dlm ORDER BY ssot__Id__c LIMIT 200 OFFSET 0\",\"rowLimit\":200},\"dataspace\":\"default\"}" })
  ```
  The activation read names the source DMO in `activationTargetSubjectConfig.developerName` and the activated columns in `attributesConfig.attributes` (`entityName`, `name`). `dataspace` is the source's data space (`default` in these examples). SQL results come back as `data` (one array per row) with column names in `metadata`. A facade call succeeds with `201` and its payload under `result`; on any other status, show the error and ask for a CSV or API payload instead.

# 7. Build: design the fields

Map each column to a type and propose a label for every field:
- **Types:** `Text` (length = longest observed value rounded up to 50, capped at 255), `Number` (precision 18, scale 2 if any value has decimals, else 0), `Boolean` (when every value is true/false/yes/no/1/0), `Date` (every value is a date) or `DateTime` (every value is a date with a time). Picklists are stored as `Text`. The object API name ends in `__mo` and every field API name in `__c`. The object label is at most 40 characters; when the user's name is longer, propose a shorter label and say so in `warningDescription` (step 8).
- **API names.** A new API name is its label's words joined by `_`, keeping the label's capitals, plus the suffix (label "Signup Code" → `Signup_Code__c`; object label "Webinar Attendee" → `Webinar_Attendee__mo`). These rules apply to the object and to every field. Words are split at spaces only. A word keeps only the letters A–Z, a–z and digits ("Q&A" → `QA`): a letter with an accent or other mark becomes its base letter (`é` → `e`), any other letter or character is dropped (`ß`, `-`), and a word left empty is skipped (test label "TEST — Webinar Attendee — 2026-12-01" → `TEST_Webinar_Attendee_20261201__mo`; "Café Visits" → `Cafe_Visits__mo`). An API name must start with a letter: when the first word starts with a digit, put `X` in front ("2026 Spend" → `X2026_Spend__c`). Cut the name before the suffix to at most 40 characters, and drop any `_` left at its end. Last, when fields get the same API name, add `_2` to the second, `_3` to the third and so on, cutting the name first so that the part before the suffix stays at most 40 characters. When no word is left, there is no API name: send no custom object name read, never say that custom object names were checked, do not show the preview or a field table or row count in its place, and ask the user for a label with at least one letter A–Z or digit (for a column, the field label to use). For an existing object, copy every API name exactly as its read returns it.
- Mark exactly one primary key (email or external id); a `Text` key is at most 255 long.

# 8. Build: preview

Render the build preview with `display_widget` — the final output of this turn, with no narration before or after a successful call; then wait for the user's answer.

- `title` names the plan by its action and object, without repeating the counts the badges carry ("Create Webinar Attendee and load data", or "Load data into Webinar Attendee" for an existing object). `fieldsBadge` / `rowsBadge` carry the field and row counts — the one place those numbers appear. `planLine` names the source and whether the load **upserts on <key label>** or **inserts only**; when the source holds personal data (emails, phones, names, addresses), it ends with "includes personal data". `orgLine` is "Writes to <org Name>" from setup check 5.
- `fieldsRows` is one row per proposed field: label, full API name with its `__c`, type with length/precision, key (Yes/blank).
- `callsDescription` lists the steps in order, in plain words: create the object, load the rows in N batches of up to 1,000, check the row count.
- `warningDescription` (the amber "Check before approving" callout) names, in plain words:
  - each part of the request this plan does not do (adding a field to a marketing object, deleting, renaming or retyping) and where to do it instead (the object's Data Management page);
  - each column of an existing object that the source lacks and that will be sent blank, which can clear its saved values;
  - a name shortened to fit the 40-character label (SKILL.md rules): "Name shortened to fit 40 characters: <name given> becomes <label>.";
  - an API name that is not the label's words joined by `_` (a replaced or dropped letter, a cut, `_2` or an added `X`, step 7): "<label> gets the API name <API name>.", with the full API name and its suffix. The characters dropped from a test label's `TEST — ` and ` — <date>` do not count;
  - a failed custom object name read, or a label read not sent for a label that is not a test label (setup check 4), such as "Café Visits" or "Q&A Attendees": "Custom object names could not be checked."

  Apart from that warning, never say that a custom object name was checked, free, available or not used.

  Omit the tile when nothing applies. Never put these in another callout.
- **A missing required column stops the preview.** Match each source header to an existing object's field by API name (without `__c`) or label, ignoring case. When the source lacks the object's primary key (`primaryKey.fields` — its read can show the key as `required: false`), or a field it marks `required: true`, the load would reject every row. Do not show the preview; name that column, ask for a source that includes it, and stop.
- `unchangedDescription` shows only for a load into an existing object: no field or row is deleted, renamed or retyped, and no Data 360 mapping is created. Omit the tile when the plan creates a new object.
- The `approve*` button sends the approval, naming the plan and the org, via `action/sendMessage`; the `revise*` button asks to change the plan. These are the only buttons; never add another.

The first block is the variable contract (`renderer.build.props.schema.json`); the second is the widget template (`renderer.build.json`). Hydrate and call `display_widget({ resourceType: "dynamic", widgetDefinition: <hydrated> })` once.

```json
{
  "$comment": "Variable contract for renderer.build.json (build mode: the preview of a marketing object build and load). Substitute each key into the matching {{token}}: a slot that is only a {{token}} becomes the typed value, a {{token}} inside a larger string interpolates as text. Then call display_widget({ resourceType: 'dynamic', widgetDefinition: <hydrated template> }) once with no {{…}} left.",
  "props": {
    "title": {
      "description": "The plan in one line, named by its action and object, without repeating the field/row counts the badges carry: e.g. \"Create Webinar Attendee and load data\". For a load into an existing object: \"Load data into Webinar Attendee\".",
      "type": "string",
      "example": "Create Webinar Attendee and load data"
    },
    "planLine": {
      "description": "Muted line: the source, and whether the load upserts on the key field or inserts only; ends with \"includes personal data\" when the source holds emails, phones, names or addresses. Example \"From webinar-attendees.csv · upserts on Email · includes personal data\".",
      "type": "string",
      "example": "From webinar-attendees.csv · upserts on Email · includes personal data"
    },
    "orgLine": {
      "description": "Muted line naming the org the writes go to, from the step 5 Organization read: \"Writes to <Org Name>\". The approve button confirms this org; never show the org Id.",
      "type": "string",
      "example": "Writes to Acme Marketing"
    },
    "fieldsBadge": {
      "description": "Proposed field count, e.g. \"2 fields\".",
      "type": "string",
      "example": "2 fields"
    },
    "rowsBadge": {
      "description": "Rows to load, e.g. \"1,240 rows\".",
      "type": "string",
      "example": "1,240 rows"
    },
    "fieldsRows": {
      "description": "One row per proposed field: label, name (API name), type (with length/precision), key (\"Yes\" on the primary key, else blank).",
      "type": "array",
      "items": {
        "type": "object"
      },
      "example": [
        {
          "label": "Email",
          "name": "Email",
          "type": "Text(100)",
          "key": "Yes"
        },
        {
          "label": "Session Attended",
          "name": "Session_Attended",
          "type": "Boolean",
          "key": ""
        }
      ]
    },
    "warningDescription": {
      "description": "What to know before approving, in plain words: each request this plan does not do (adding a field to a marketing object, deleting, renaming or retyping) with where to do it instead, each source column missing from an existing object's fields that will be sent blank and may clear existing values, when the object label was shortened to fit 40 characters, the name given and the proposed label (\"Name shortened to fit 40 characters: <name given> becomes <label>.\"), each API name with a replaced or dropped letter, a cut, _2 or an added X (\"<label> gets the API name <API name>.\"; the characters dropped from a test label's TEST prefix and date do not count), and, when a custom object name read failed, or the label read was not sent for a label that is not a test label, \"Custom object names could not be checked.\". Omit the tile when nothing applies.",
      "type": "string",
      "example": "Session Date is not in the CSV, so it will be sent blank and can clear the saved date on rows with the same Email. Adding the Attended Live field is not done here: add it on Webinar Attendee's Data Management page."
    },
    "callsDescription": {
      "description": "The steps in order, in plain words: create the object and its fields, load the rows in batches, check the row count. No endpoint, call or chunk terms.",
      "type": "string",
      "example": "1) Create the Webinar Attendee marketing object with 2 fields. 2) Load 1,240 rows in 2 batches, updating rows with the same Email. 3) Check the row count."
    },
    "unchangedDescription": {
      "description": "Only for a load into an existing object; omit the tile when the plan creates a new object. What will not change: no field or row is deleted, renamed or retyped, and no Data 360 mapping is created.",
      "type": "string",
      "example": "No field or row on Webinar Attendee is deleted, renamed or retyped, and no Data 360 mapping is created. Nothing is written until you approve."
    },
    "approveLabel": {
      "description": "Approve button label, e.g. \"Approve and create\".",
      "type": "string",
      "example": "Approve and create"
    },
    "approveMsg": {
      "description": "Message sent on click: approves exactly this preview by its title and names the org.",
      "type": "string",
      "example": "Approve: create Webinar Attendee and load data in Acme Marketing."
    },
    "reviseLabel": {
      "description": "Revise button label, e.g. \"Revise\".",
      "type": "string",
      "example": "Revise"
    },
    "reviseMsg": {
      "description": "Message sent on click: asks to change the plan before anything is written.",
      "type": "string",
      "example": "Revise the Webinar Attendee plan before creating anything."
    }
  }
}
```
```json
{
  "renderer": {
    "componentOverrides": {
      "$": {
        "definition": "tile/widget",
        "attributes": {},
        "children": [
          {
            "definition": "tile/column",
            "attributes": {
              "gap": "md"
            },
            "children": [
              {
                "definition": "tile/column",
                "attributes": {
                  "gap": "xs"
                },
                "children": [
                  {
                    "definition": "tile/row",
                    "attributes": {
                      "justify": "between",
                      "align": "center",
                      "isWrapped": true
                    },
                    "children": [
                      {
                        "definition": "tile/text",
                        "attributes": {
                          "text": "{{title}}",
                          "variant": "h3",
                          "weight": "semibold"
                        }
                      },
                      {
                        "definition": "tile/badge",
                        "attributes": {
                          "label": "Marketing object",
                          "variant": "secondary"
                        }
                      }
                    ]
                  },
                  {
                    "definition": "tile/text",
                    "attributes": {
                      "text": "{{planLine}}",
                      "color": "muted"
                    }
                  },
                  {
                    "definition": "tile/text",
                    "attributes": {
                      "text": "{{orgLine}}",
                      "color": "muted"
                    }
                  }
                ]
              },
              {
                "definition": "tile/row",
                "attributes": {
                  "gap": "sm",
                  "align": "center",
                  "isWrapped": true
                },
                "children": [
                  {
                    "definition": "tile/badge",
                    "attributes": {
                      "label": "{{fieldsBadge}}",
                      "variant": "secondary"
                    }
                  },
                  {
                    "definition": "tile/badge",
                    "attributes": {
                      "label": "{{rowsBadge}}",
                      "variant": "secondary"
                    }
                  }
                ]
              },
              {
                "definition": "tile/table",
                "attributes": {
                  "caption": "Proposed fields",
                  "appearance": "striped",
                  "size": "sm",
                  "columns": [
                    {
                      "key": "label",
                      "header": "Field"
                    },
                    {
                      "key": "name",
                      "header": "API name"
                    },
                    {
                      "key": "type",
                      "header": "Type"
                    },
                    {
                      "key": "key",
                      "header": "Key"
                    }
                  ],
                  "rows": "{{fieldsRows}}"
                }
              },
              {
                "definition": "tile/callout",
                "attributes": {
                  "variant": "warning",
                  "title": "Check before approving",
                  "description": "{{warningDescription}}"
                }
              },
              {
                "definition": "tile/callout",
                "attributes": {
                  "variant": "info",
                  "title": "Calls that will run",
                  "description": "{{callsDescription}}"
                }
              },
              {
                "definition": "tile/callout",
                "attributes": {
                  "variant": "info",
                  "title": "What will not change",
                  "description": "{{unchangedDescription}}"
                }
              },
              {
                "definition": "tile/separator",
                "attributes": {}
              },
              {
                "definition": "tile/row",
                "attributes": {
                  "gap": "sm",
                  "align": "center",
                  "isWrapped": true
                },
                "children": [
                  {
                    "definition": "tile/button",
                    "attributes": {
                      "label": "{{approveLabel}}",
                      "variant": "primary",
                      "actions": {
                        "click": [
                          {
                            "definition": "action/sendMessage",
                            "attributes": {
                              "content": "{{approveMsg}}"
                            }
                          }
                        ]
                      }
                    }
                  },
                  {
                    "definition": "tile/button",
                    "attributes": {
                      "label": "{{reviseLabel}}",
                      "variant": "secondary",
                      "actions": {
                        "click": [
                          {
                            "definition": "action/sendMessage",
                            "attributes": {
                              "content": "{{reviseMsg}}"
                            }
                          }
                        ]
                      }
                    }
                  }
                ]
              }
            ]
          }
        ]
      }
    }
  }
}
```

# 9. Approve, verify the org, then create

Only after the user clicks the step 8 approve button. The preview states the org Name back from setup check 5, so the click confirms the plan and that the org is the intended target. If the user says the org is wrong, stop — do not write.

**Create the object.** Send the full API names (`__mo` on the object, `__c` on every field); every field needs `name`, `label` and `type`, plus `length` for `Text` and `precision`/`scale` for `Number`. `primaryKey.fields` names the key field, and the key field **must** carry `"required": true` (without it create returns `400 INVALID_FIELD` "The primary key field … must be required").
```
dispatch(method: "POST", url: "/services/data/<apiVersion>/connect/marketing/objects",
  body: {
    "name": "Webinar_Attendee__mo",
    "label": "Webinar Attendee",
    "description": "Webinar attendees loaded from CSV",
    "fields": [
      { "name": "Email__c", "label": "Email", "type": "Text", "length": 100, "required": true },
      { "name": "Session_Attended__c", "label": "Session Attended", "type": "Boolean" },
      { "name": "Session_Date__c", "label": "Session Date", "type": "Date" }
    ],
    "primaryKey": { "fields": [ { "fieldName": "Email__c" } ] }
  })
```
Create is always asynchronous: it returns `202` with `{ name, label, status: "pending_creation", createdDate }`. Errors are an array of `{ errorCode, message, fields }`:
- `400 DUPLICATE_NAME` — the name is taken. Show the existing object and offer to load into it, as a new preview.
- `400 INVALID_TYPE` on a `Date` or `DateTime` field — this org does not have those types yet. Offer a new preview with those fields as `Text`.
- `400 STRING_TOO_LONG` — a label is too long (an object label is at most 40 characters). Offer a new preview with a shorter label.
- `403 INSUFFICIENT_ACCESS` — the user lacks the Marketing Object manage permission. Stop and say so.
- `404` — the API is not available on this org. Stop and report it.

**Wait until it is ready, then load.** Re-read the object until `status` is `ready`, up to 10 reads; creation usually takes a few seconds. If the client can run a script, poll from it with a 2-second pause between reads, and send the first step 10 load chunk as soon as `ready` comes back.
```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/connect/marketing/objects/Webinar_Attendee__mo")
```
On `failed`, stop and report it. If it is still not `ready` after 10 reads, show the confirm card: the object is still being created; confirm checks again and loads when it is ready, decline stops with nothing loaded.

# 10. Load data

Route by the approved preview, in CSV chunks of up to 1,000 rows. `data` is CSV text whose header matches the `derivedTypes` keys: the field API names without `__c`. `derivedTypes` repeats each field's definition (`type`, `label`, `length` or `precision`/`scale`) as the object's read (step 2) returns it. Every field with `required: true`, and the key named in `primaryKey.fields` whatever its `required` reads, adds `"nullable": false`; the key also adds `keyInfo:{ ordinality: 1 }`. Without `nullable: false` the upsert rejects every row with `400 BAD_REQUEST` "some of the data in the CSV file was invalid". Write `Date` values as `yyyy-MM-dd` and `DateTime` values as `yyyy-MM-ddTHH:mm:ssZ` in UTC. **The route must match the preview — these are different operations, not interchangeable:**

- **Upsert on the key** (existing rows with the same key are updated) → POST to `/services/data/<apiVersion>/connect/mko/objects/records/upsert` with `csvHeaders` → `{ totalRecordsImported }`.
- **Insert only** (existing keys must be rejected, not silently updated) → POST the same body without `csvHeaders`, plus `"failOnExistingRecords": true, "identifyAllFailedRecords": true`, to `/services/data/<apiVersion>/connect/mko/objects/records/insert` → `{ totalRecordsProcessed }`.

**`csvHeaders` is required on upsert.** It is the CSV header row as an array, in column order. The server checks it against the object's fields before reading any rows. It must name **every** field on the object, with the `__c` suffix optional, and nothing else. So an upsert always carries every column. When the source lacks a column of an existing object, add that column with empty values and say so in the preview's "Check before approving" callout; a required column is never sent blank (step 8 stops instead). These 400s mean a header problem, not bad CSV content:
- "The request contains errors. Verify the CSV file and try again." → `csvHeaders` is missing or empty.
- "The columns in the uploaded file don't match the marketing object's columns. … Missing <field>" → a field is not in `csvHeaders`.
- The same message with no field named → `csvHeaders` has a different number of entries than the object has fields.

**Build the load once.** If the client can run a script that calls dispatch, do the whole load in that one script: read the object (step 2), build `derivedTypes` and `csvHeaders` from it, build the CSV from the source once, and POST the chunks in order, stopping at the first failure. Otherwise build the CSV once and reuse it for every call; never rebuild it in a later turn.

```
dispatch(method: "POST", url: "/services/data/<apiVersion>/connect/mko/objects/records/upsert",
  body: { "objectApiName": "Webinar_Attendee__mo",
          "data": "Email,Session_Attended,Session_Date\nana@example.com,true,2026-10-14",
          "csvHeaders": ["Email", "Session_Attended", "Session_Date"],
          "derivedTypes": { "Email": { "type": "Text", "length": 100, "label": "Email", "nullable": false, "keyInfo": { "ordinality": 1 } },
                            "Session_Attended": { "type": "Boolean", "label": "Session Attended" },
                            "Session_Date": { "type": "Date", "label": "Session Date" } } })
```

On a multi-chunk load, report each chunk's result. If a chunk fails, stop, say in plain words why it failed, and take the rows loaded from the step 11 row count, not from the error's failure count or row number.

# 11. Verify and hand off

- Compare rows loaded with the source count: `totalRecords` from `GET /connect/mko/objects/schema` (SKILL.md step 3).
- Re-read the object (step 2), check the fields against the preview, and list any differences.
- Re-render the field list (SKILL.md steps 3–4) titled "Fields now available for personalization". It is the only output: no text report before or after it. Its callout carries the result: `calloutVariant` `success` (or `warning` when rows failed), `calloutTitle` "Loaded <n> of <m> rows", and `calloutDescription` naming the object and fields created, the rows that failed with the reason in plain words, and the next steps below.
- **View in Salesforce.** `<org host>` is the host of any dispatch response `url` with any port removed (such as `:9443`), always over `https://`; when no response carries a full `url`, leave the link out. Fields and records: `https://<org host>/lightning/app/standard__EasyMarketing/n/standard-MciDataPipelines?mci__tab=marketing-objects&mci__record=<ObjectApiName>`, with the full `__mo` API name.
- **Next steps** (in the callout): use the fields in copy (`content-draft`), add dynamic content rules (`content-personalize`) or use the object in a flow (`marketing-flow-build`). Name the tasks to the user, not the skills.

**On error** say in plain words which step failed and why, what was already created, and what was not changed. Quote the error's message only when it names something the user can fix; never show status or error codes. Nothing is rolled back without a new approved preview.
