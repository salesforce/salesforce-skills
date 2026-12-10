# Agentic Campaign Create: review card and steps 7 to 9

Read this file for a revise, a send for approval, activation or a Continue-mode request. The Rules and steps 0 to 6 in `SKILL.md` still apply.

## Review card: before sending for approval

Before sending for approval, render the review card (`renderer.review.json`) instead of the plan card. It shows what will be sent and the launch checks, and its primary button is the explicit yes. Hydrate `renderer.review.json` as written: never reuse the plan card or its accordions, never add a table, and never add rows. Build it from the campaign read you just made; it needs no other call. When SMS is not in `channels`, delete the SMS content row and the separator before it, and add no SMS line anywhere else (no "SMS: Not included"); leave the other tiles as they are. Add no text of your own to the card, such as a line about this skill. The segment row covers both segment checks (attached and generated); approval is the step itself, not a row.

- `statusLabel`/`statusVariant`: "Review"/`info` before sending for approval (step 8), "Not ready"/`warning` when a check fails. `subtitle` is as on the plan card.
- `budgetLabel` is the plan's `budget` as currency; `budgetCaption` says "across N channels" and names them. The plan has one total, not a split per channel; never invent one. When budget tracking is off for the business unit (1a), delete the budget column (both texts) and add the channels to `subtitle` instead; never show "Not tracked" as the big number.
- One check row each for the segment, the email content and the SMS content; omit the row for a channel that is not in the plan. A passing row has icon `check-circle`, badge "Ready"/`success` and a detail naming the segment and its member count, or the content items. A failing row has icon `alert-triangle`, badge "Missing"/`warning` and says what is missing. `checksSummary` counts them, for example "2 of 3 ready".
- The callout is fixed text and always a `note` (the irreversible-approval caveat is a caution to read, not a status): `calloutTitle` "Approval cannot be withdrawn" and `calloutDescription` exactly "Sending submits this plan to <business unit MasterLabel>'s approval flow. An approval request cannot be withdrawn once sent. Nothing is activated." Add nothing to it. When a check fails, keep it a `note` titled "Not ready to send" that says how the fix is made — the "Not ready" verdict is already carried by the status badge and the failing "Missing" rows, so the callout guides the fix rather than repeating the status in a third color.
- Buttons. All checks pass: primary "Confirm and send", secondary "Revise the plan". A check fails: primary names the fix ("Pick an audience", "Add SMS content"), secondary "Re-run checks".

```json
{
  "$comment": "Variable contract for renderer.review.json, the review card with go/no-go check rows: the review before sending for approval (step 8). This skill never activates, so there is no activation review. Substitute each key into the matching {{token}}; omit the email or SMS check row when that channel is not in the plan; call display_widget({ resourceType: 'dynamic', widgetDefinition: <hydrated template> }) once with no {{…}} left. Realistic values: sample-data.review.json.",
  "props": {
    "title": {
      "description": "Card title: the campaign name.",
      "type": "string",
      "example": "November Email Clicks"
    },
    "statusLabel": {
      "description": "Header badge: \"Review\" when every check passes before sending for approval, \"Not ready\" when a check fails.",
      "type": "string",
      "example": "Review"
    },
    "statusVariant": {
      "description": "Badge variant: info for Review, warning for Not ready.",
      "type": "string",
      "example": "info"
    },
    "subtitle": {
      "description": "One muted line: business-unit MasterLabel, the goal in words with its target, and the flight dates.",
      "type": "string",
      "example": "default Business Unit · 400 email clicks · Nov 1 – Nov 30"
    },
    "budgetLabel": {
      "description": "The plan's total budget, formatted as currency.",
      "type": "string",
      "example": "$5,000"
    },
    "budgetCaption": {
      "description": "How the budget is spread: across N channels, naming them. The plan has one total, never a per-channel split; never invent one.",
      "type": "string",
      "example": "across 2 channels · Email, SMS"
    },
    "checksSummary": {
      "description": "How many checks pass, e.g. \"3 of 3 ready\" or \"2 of 3 ready\".",
      "type": "string",
      "example": "3 of 3 ready"
    },
    "segmentIcon": {
      "description": "check-circle when the segment check passes, alert-triangle when it fails.",
      "type": "string",
      "example": "check-circle"
    },
    "segmentDetail": {
      "description": "What was found for the segment, or what is missing. Name the segment and its member count.",
      "type": "string",
      "example": "Spring Shoppers · 1,200 members"
    },
    "segmentBadge": {
      "description": "Ready or Missing.",
      "type": "string",
      "example": "Ready"
    },
    "segmentBadgeVariant": {
      "description": "success for Ready, warning for Missing.",
      "type": "string",
      "example": "success"
    },
    "emailIcon": {
      "description": "check-circle when the email content check passes, alert-triangle when it fails.",
      "type": "string",
      "example": "check-circle"
    },
    "emailDetail": {
      "description": "What was found for the email content, or what is missing. Name the content item(s).",
      "type": "string",
      "example": "Spring Welcome Email"
    },
    "emailBadge": {
      "description": "Ready or Missing.",
      "type": "string",
      "example": "Ready"
    },
    "emailBadgeVariant": {
      "description": "success for Ready, warning for Missing.",
      "type": "string",
      "example": "success"
    },
    "smsIcon": {
      "description": "check-circle when the SMS content check passes, alert-triangle when it fails.",
      "type": "string",
      "example": "check-circle"
    },
    "smsDetail": {
      "description": "What was found for the SMS content, or what is missing. Name the content item(s).",
      "type": "string",
      "example": "Spring Welcome SMS"
    },
    "smsBadge": {
      "description": "Ready or Missing.",
      "type": "string",
      "example": "Ready"
    },
    "smsBadgeVariant": {
      "description": "success for Ready, warning for Missing.",
      "type": "string",
      "example": "success"
    },
    "calloutVariant": {
      "description": "note in both cases: the irreversible-approval caveat is a caution to read (not a status), and when a check fails the 'Not ready' verdict is already carried by the status badge and the failing rows, so the callout stays a note that guides the fix rather than a second status color.",
      "type": "string",
      "example": "note"
    },
    "calloutTitle": {
      "description": "Callout title, e.g. \"Approval cannot be withdrawn\" or \"Not ready to send\".",
      "type": "string",
      "example": "Approval cannot be withdrawn"
    },
    "calloutDescription": {
      "description": "What happens on confirm and that it cannot be undone; when a check fails, what is missing and how it gets fixed.",
      "type": "string",
      "example": "Sending starts this business unit's approval flow. Once sent, the request cannot be withdrawn and the plan cannot be changed."
    },
    "primaryLabel": {
      "description": "Primary button: \"Confirm and send\", or the fix when a check fails, e.g. \"Pick a segment\" or \"Add SMS content\".",
      "type": "string",
      "example": "Confirm and send"
    },
    "primaryMsg": {
      "description": "Chat message the primary button sends, naming the campaign. The button only sends this message.",
      "type": "string",
      "example": "Yes, send November Email Clicks for approval."
    },
    "secondaryLabel": {
      "description": "Secondary button: \"Revise the plan\" or \"Re-run checks\" when a check failed.",
      "type": "string",
      "example": "Revise the plan"
    },
    "secondaryMsg": {
      "description": "Chat message the secondary button sends, naming the campaign.",
      "type": "string",
      "example": "I want to revise the November Email Clicks plan."
    }
  }
}
```
```json
{
  "renderer": {
    "componentOverrides": {
      "$": {
        "type": "mosaic",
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
                          "label": "{{statusLabel}}",
                          "variant": "{{statusVariant}}"
                        }
                      }
                    ]
                  },
                  {
                    "definition": "tile/text",
                    "attributes": {
                      "text": "{{subtitle}}",
                      "color": "muted"
                    }
                  }
                ]
              },
              {
                "definition": "tile/column",
                "attributes": {
                  "gap": "xs"
                },
                "children": [
                  {
                    "definition": "tile/text",
                    "attributes": {
                      "text": "{{budgetLabel}}",
                      "variant": "display"
                    }
                  },
                  {
                    "definition": "tile/text",
                    "attributes": {
                      "text": "{{budgetCaption}}",
                      "variant": "caption",
                      "color": "muted"
                    }
                  }
                ]
              },
              {
                "definition": "tile/separator",
                "attributes": {}
              },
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
                      "text": "Launch checks",
                      "weight": "semibold"
                    }
                  },
                  {
                    "definition": "tile/text",
                    "attributes": {
                      "text": "{{checksSummary}}",
                      "variant": "caption",
                      "color": "muted"
                    }
                  }
                ]
              },
              {
                "definition": "tile/row",
                "attributes": {
                  "justify": "between",
                  "align": "center",
                  "isWrapped": true
                },
                "children": [
                  {
                    "definition": "tile/row",
                    "attributes": {
                      "gap": "sm",
                      "align": "center"
                    },
                    "children": [
                      {
                        "definition": "tile/icon",
                        "attributes": {
                          "name": "{{segmentIcon}}",
                          "size": "sm",
                          "alt": ""
                        }
                      },
                      {
                        "definition": "tile/column",
                        "attributes": {
                          "gap": "xs"
                        },
                        "children": [
                          {
                            "definition": "tile/text",
                            "attributes": {
                              "text": "Audience",
                              "weight": "semibold"
                            }
                          },
                          {
                            "definition": "tile/text",
                            "attributes": {
                              "text": "{{segmentDetail}}",
                              "variant": "caption",
                              "color": "muted"
                            }
                          }
                        ]
                      }
                    ]
                  },
                  {
                    "definition": "tile/badge",
                    "attributes": {
                      "label": "{{segmentBadge}}",
                      "variant": "{{segmentBadgeVariant}}"
                    }
                  }
                ]
              },
              {
                "definition": "tile/separator",
                "attributes": {}
              },
              {
                "definition": "tile/row",
                "attributes": {
                  "justify": "between",
                  "align": "center",
                  "isWrapped": true
                },
                "children": [
                  {
                    "definition": "tile/row",
                    "attributes": {
                      "gap": "sm",
                      "align": "center"
                    },
                    "children": [
                      {
                        "definition": "tile/icon",
                        "attributes": {
                          "name": "{{emailIcon}}",
                          "size": "sm",
                          "alt": ""
                        }
                      },
                      {
                        "definition": "tile/column",
                        "attributes": {
                          "gap": "xs"
                        },
                        "children": [
                          {
                            "definition": "tile/text",
                            "attributes": {
                              "text": "Email content",
                              "weight": "semibold"
                            }
                          },
                          {
                            "definition": "tile/text",
                            "attributes": {
                              "text": "{{emailDetail}}",
                              "variant": "caption",
                              "color": "muted"
                            }
                          }
                        ]
                      }
                    ]
                  },
                  {
                    "definition": "tile/badge",
                    "attributes": {
                      "label": "{{emailBadge}}",
                      "variant": "{{emailBadgeVariant}}"
                    }
                  }
                ]
              },
              {
                "definition": "tile/separator",
                "attributes": {}
              },
              {
                "definition": "tile/row",
                "attributes": {
                  "justify": "between",
                  "align": "center",
                  "isWrapped": true
                },
                "children": [
                  {
                    "definition": "tile/row",
                    "attributes": {
                      "gap": "sm",
                      "align": "center"
                    },
                    "children": [
                      {
                        "definition": "tile/icon",
                        "attributes": {
                          "name": "{{smsIcon}}",
                          "size": "sm",
                          "alt": ""
                        }
                      },
                      {
                        "definition": "tile/column",
                        "attributes": {
                          "gap": "xs"
                        },
                        "children": [
                          {
                            "definition": "tile/text",
                            "attributes": {
                              "text": "SMS content",
                              "weight": "semibold"
                            }
                          },
                          {
                            "definition": "tile/text",
                            "attributes": {
                              "text": "{{smsDetail}}",
                              "variant": "caption",
                              "color": "muted"
                            }
                          }
                        ]
                      }
                    ]
                  },
                  {
                    "definition": "tile/badge",
                    "attributes": {
                      "label": "{{smsBadge}}",
                      "variant": "{{smsBadgeVariant}}"
                    }
                  }
                ]
              },
              {
                "definition": "tile/callout",
                "attributes": {
                  "variant": "{{calloutVariant}}",
                  "title": "{{calloutTitle}}",
                  "description": "{{calloutDescription}}"
                }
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
                      "label": "{{primaryLabel}}",
                      "variant": "primary",
                      "actions": {
                        "click": [
                          {
                            "definition": "action/sendMessage",
                            "attributes": {
                              "content": "{{primaryMsg}}"
                            }
                          }
                        ]
                      }
                    }
                  },
                  {
                    "definition": "tile/button",
                    "attributes": {
                      "label": "{{secondaryLabel}}",
                      "variant": "secondary",
                      "actions": {
                        "click": [
                          {
                            "definition": "action/sendMessage",
                            "attributes": {
                              "content": "{{secondaryMsg}}"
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

## 7. Revise on request

Re-read the campaign (step 6) and continue only when `status` is `PlanReady`. Once a campaign has been sent for approval (`approvalStatus` `Pending` or `Approved`), this skill does not revise it; say so and stop. Show the change as before → after, end with "Apply this change?", and on a yes call `d360_mes_campaign_revise`. `goalBasedCampaignId` sits beside the wrapper, and the wrapper holds only the changed fields:
```
{"goalBasedCampaignId":"<goalBasedCampaignId>","goalBasedCampaignReviseInputRepresentation":{"budget":15000}}
```
A request to shift weight between channels ("lean more on SMS, less on Email") cannot be applied: the plan is one flow that picks the channel for each person, so there is no split to move. Say so in one line and offer what can change: the channels in the plan, or the content for a channel. Changeable fields: `name`, `channels`, `budget` (whole dollars), `duration` (`startDate`/`endDate` as `YYYY-MM-DDTHH:MM:SS`), `goal` (`type`, `target`; `type` is a `goalId` from the step 2 goals read, never another value), `audience` (`mesDefined`, `segmentDescription` or `segmentId`), `content`, `groundingBriefId`, `groundingMarketingProgramId`. If the call returns a missing-parameter error, report it and stop rather than guessing another shape. Then wait (step 6) and re-preview.

## 8. Send for approval (irreversible)

When the user asks (the primary button or a clear request), re-read the campaign; it must be `PlanReady` with `approvalStatus` `Draft`. If `approvalRequired` is `false`, do not call approve (it is rejected with "Campaign plan approval is disabled for this business unit"): say this business unit launches without approval, so the plan is ready for the user to activate in Marketing Cloud (step 9), and stop.

**Launch-readiness check, before anything is sent.** An approved plan cannot be changed, so check here that the user will be able to activate it:
- a segment is attached: `audience.segmentId` is not empty;
- that segment is ready: `audience.segmentGenerationStatus` is `COMPLETE` (on `GENERATING`, re-read on the step 0 cadence for up to 30 seconds; if it is still not ready, render the review card with the segment row "Preparing" and a "Re-run checks" button rather than waiting longer);
- every channel in `channels` has at least one item in its `plan.content` list.

If any check fails, do not offer to send. Render the review card with the failed checks marked "Missing" and the fix on the primary button: pick a segment (step 2) or add the channel's content. Apply the fix with a revise (step 7) while the campaign is still `PlanReady`, then run the checks again. Never send a plan that could not be activated.

When every check passes, render the review card: status "Review", all checks "Ready", and a callout saying an approval request cannot be withdrawn once sent. The primary "Confirm and send" button is the explicit yes. The request that starts this step ("send it for approval", the plan card's "Send for approval" button) gets the review card, even when it names the campaign; that request is not the explicit yes. Write no text before or after the card, end the turn, and call approve only on a later message that confirms it ("Confirm and send", or a clear yes to the review card). On that yes call `d360_mes_campaign_approve` with `{"goalBasedCampaignId":"<id>"}`. Approve returns only once the submission is done, so re-read once right away (step 0 cadence if it is not yet `Pending` or `Approved`). Then reply with one line rather than a new card: the campaign name, "Awaiting approval", that it went to the approval flow set up for this business unit, a link to the campaign in Marketing Cloud (`https://<instanceUrl>/lightning/r/CampaignOptimizationPlan/<goalBasedCampaignId>/view`), and to say "check status" later. The business unit's approval flow decides who approves, so never name or promise an approver, and if the user asks to send it to a particular person or role, say the approval flow decides who reviews it. This skill never approves on anyone's behalf.

If approve fails, nothing was sent; report it in one line, always include a link to the campaign in Marketing Cloud so the user can submit it for approval there (`https://<instanceUrl>/lightning/r/CampaignOptimizationPlan/<goalBasedCampaignId>/view`), and do not retry. This link is the deeplink the user falls back to whenever the host blocks or rejects the approval request, including an unrecognized error: never report a failed approval without it. By error code:
- `NO_APPROVAL_FLOW_CONFIGURED`: no approval flow is set up for this business unit; an admin must set one up in Agentic Campaigns setup.
- `APPROVAL_FLOW_NOT_ACTIVE`: the business unit's approval flow is not active; an admin must activate it.
- `SEGMENT_NOT_READY`: the audience is not ready yet; re-read on the step 0 cadence and run the checks again.
- `CAMPAIGN_PLAN_APPROVAL_DISABLED`: this business unit launches without approval (as for `approvalRequired: false`, above). Whenever a re-read shows `Approved`, run the launch-readiness checks once more and render the plan card: status "Approved", and a callout saying the plan is approved and ready, that this skill stops here, and that the user activates it in Marketing Cloud when ready, which starts sending and cannot be undone. If a check now fails, say in the callout that this campaign cannot be activated as approved and offer to create a new one with the segment and content attached before approval; never revise an `Approved` campaign.

## 9. Activation is the user's (never activate)

This skill does not activate. When the user asks to activate, go live, launch, or prune an arm of a live campaign, never call the activate or prune-arm tools (the Rules forbid both) and never try another tool or path to do it. Re-read the campaign and reply with one line: its status, and that activation (or a change to a live campaign) is their step in Marketing Cloud; if it is not yet `Approved` and `approvalRequired` is `true`, say it is still awaiting approval instead. For optimizing a live campaign (per-person decisions, stopping an arm, shifting weight between arms), say the Campaign Agent in Marketing Cloud manages that once the campaign is live; for how it is doing, offer `campaign-pulse` now and `campaign-performance` for results.

When a Continue-mode re-read shows the user has activated it (`status` `Active`), confirm the operational campaign by the `standardCampaignId` from the re-read (the Campaign Agent may rename campaigns, so never match on the name):

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
  queryParams: { "q": "SELECT Id, Name, Status, Type, StartDate, EndDate FROM Campaign WHERE Id = '<standardCampaignId>' AND Type = 'MES'" })
```
Then render the plan card: status "Active", a callout saying it sends from `startDate` (if `startDate` is in the future, say sending starts on that date, never that it has started), with the operational campaign linked through `recordUrl` (`https://<instanceUrl>/lightning/r/Campaign/<Campaign Id>/view`) and `recordLabel` "View in Salesforce", never in the callout text. The buttons hand off to `campaign-pulse` and `campaign-calendar`; `campaign-performance` covers results later.
