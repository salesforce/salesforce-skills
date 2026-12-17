# Salesforce in Grok Bot

The Salesforce sales suite for Grok Bot and Cursor: pipeline, deals, accounts, prospecting, and
daily productivity, grounded live on your org's schema through the Salesforce Headless 360 MCP
server.

Every call runs as the signed-in Salesforce user, so field-level security, object permissions,
and sharing rules apply as they do in Salesforce.

## Blitz test build

This copy also ships a **mock Google Workspace** server (`workspace`: Gmail, Calendar and Drive
tools) with fixed data that matches the Blitz test org. Drafts, sends and new events stay inside
the mock: nothing is sent or booked. It needs `python3` on the agent's machine and no other
installs.

## Admin setup

Setup takes a Salesforce admin and a Cursor team admin. It is done once per team; after that,
each user signs in to Salesforce on first use.

### 1. Activate Headless 360 (Salesforce admin)

In Salesforce Setup, open **MCP Servers** and activate **Headless 360**. The org needs API
version 67.0 or later.

### 2. Create an External Client App (Salesforce admin)

**Recommended:** in Salesforce, open **Salesforce Go**, search for **Salesforce in Grok**, and go
through its configuration. It sets up the External Client App for you.

**Alternatively**, create the app by hand. In Setup, open **External Client App Manager**, select
**New External Client App**, turn on **Enable OAuth**, and set only these (leave everything else
at its default):

- **Callback URLs**, one per line:

  ```
  https://www.cursor.com/agents/mcp/oauth/callback
  https://www.cursor.com/bot/mcp/oauth/callback
  ```
- **OAuth Scopes:** select exactly these two and nothing broader:
  - **Access Salesforce hosted MCP servers** (`mcp_api`)
  - **Perform requests at any time** (`refresh_token`, `offline_access`)

  The second one is easy to miss because the picker labels scopes by description rather than by
  value. Without it, users have to sign in again every time their access token expires. Do not
  add **Full access** (`full`).
- **Security:**
  - Select **Issue JSON Web Token (JWT)-based access tokens for named users**. Without it,
    Salesforce issues opaque tokens and every tool call fails with `JWT Token is required`.
  - Keep **Require Proof Key for Code Exchange (PKCE)** and **Require Secret for Web Server
    Flow** on.
  - Do not enable the **JWT Bearer Flow**, which is a different feature and needs a certificate.

Save, then on the app's **Policies** tab:

- **Permitted Users:** Admin approved users are pre-authorized. Then give users access to the app
  through permission sets.
- **Refresh Token Policy:** set refresh tokens to expire (for example, **Expire refresh token
  if not used for** a period your security policy allows) rather than keeping them valid until
  revoked. Users sign in again after a token expires.

Copy the Consumer Key and Consumer Secret from **Settings** > **Consumer Key and Secret**.

A new External Client App can take up to 30 minutes to propagate. Until it does, sign-in fails
with `invalid_client_id`; wait rather than recreating the app.

### 3. Configure the plugin (Cursor team admin)

In the Cursor dashboard, open the team marketplace, select **Salesforce in Grok Bot**, and select
**Configure**. Fill in:

| Field | Value |
| --- | --- |
| Salesforce MCP server URL | Keep the default, `https://api.salesforce.com/platform/mcp/v1/platform/headless-360`. |
| Salesforce Consumer Key | The Consumer Key from step 2. |
| Salesforce Consumer Secret | The Consumer Secret from step 2. |

Users then sign in to Salesforce the first time a skill calls the server.

## Approvals for changes

`dispatch` can change org configuration or data, for example creating or deactivating users,
assigning permission sets, or deploying Apex. Configure your client to ask for approval before it
runs `dispatch`, and let `dispatch_readonly` run without approval. Try configuration changes in a
sandbox or Developer org before production.

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| `invalid_client_id` at sign-in | The External Client App is new. Wait up to 30 minutes, then retry. Otherwise check the Consumer Key. |
| `redirect_uri_mismatch` | A callback URL is missing from the External Client App. Add both from step 2. |
| `invalid_client` or a secret error | The Consumer Secret is wrong or missing, or **Require Secret for Web Server Flow** is off. Copy both again from the same app. |
| "JWT Token is required" | Turn on JWT-based access tokens for named users in the External Client App. |
| Signed in, but tools fail with a permission error | Headless 360 is not activated, or the user lacks API access. Check step 1 and the user's profile or permission sets. |
| `OAUTH_APP_BLOCKED` or "user is not admin approved" | Assign the user a permission set that gives access to the External Client App. |

## Docs

- Salesforce in Grok Bot help (official): https://help.salesforce.com/s/articleView?id=platform.grok_about.htm&type=5
- Headless 360 MCP server: https://developer.salesforce.com/docs/platform/hosted-mcp-servers/references/reference/headless-360-mcp.html
- Create an External Client App: https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/create-external-client-app.html
- Configure Cursor: https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/cursor.html
