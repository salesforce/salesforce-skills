# Salesforce

A Claude plugin that brings your Salesforce data and intelligence into Claude. Ask Claude for account context, call prep, pipeline reviews, campaign plans, store insights, and more. The plugin works out of the box, and you can adapt it to how your teams work.

## What You Get

The Salesforce plugin includes ready-to-use skills for sales, revenue, marketing, and commerce teams.

- **Sales:** Account executives start their day with a briefing on meetings, deals closing soon, and customer emails. They also prep for calls, follow up after them, and draft outreach. Sales leaders review their team's pipeline and get coaching questions for each at-risk deal.

- **Revenue Cloud:** Revenue operations teams manage quotes, orders, approvals, the product catalog, and assets.

- **Marketing:** Marketers plan and build campaigns, create segments and lists, draft and personalize content, and build marketing flows.

- **B2B Commerce:** Commerce teams check store, product, inventory, and account performance. They also place orders and manage carts for buyers, handle buyer quotes, and create promotions.

Connect Salesforce, and optionally connect email, calendar, productivity, and document services for more context.

## Before You Start

- **Salesforce:** Enterprise Edition or higher, with Flex Credits.

- **Claude:** a Claude plan that includes Claude Cowork.

- **Product licenses:** additional Salesforce products or licenses, depending on the skill.

## Quick Start

For the complete setup walkthrough, see [SETUP.md](SETUP.md).

### 1. Set Up Salesforce (Salesforce Admin)

A Salesforce admin completes a one-time setup in Salesforce and then gives the Claude owner the consumer key and consumer secret. See [Set Up Salesforce in Claude](https://help.salesforce.com/s/articleView?id=platform.set_up_salesforce_in_claude.htm&type=5) in Salesforce Help.

### 2. Turn On the Plugin

Make sure the Salesforce plugin is installed and turned on in Claude.

### 3. Connect Salesforce

The Claude owner enters the consumer key and consumer secret from your admin when adding the Salesforce connector. Then sign in to the Salesforce connector. To use optional services, such as email or calendar, connect them separately in Claude.

### 4. Try It

Ask Claude something in plain language, such as "What's my day look like?" or "Review my pipeline."

## Move from the Beta Release

The generally available version uses a different Salesforce MCP server and a new way to connect, so your beta setup doesn't carry over.

1. Complete the setup for the generally available version.

2. Move your users to the new plugin and connection.

3. After everyone has moved, turn off the beta connection and uninstall the beta plugin.

The beta release keeps working for a limited time.

## Skills

Salesforce skills match how your teams already work in Salesforce. Ask Claude in plain language, or type `/` to run a specific skill. For the skills available in each product area, see [About Claudeforce](https://help.salesforce.com/s/articleView?id=platform.what_is_claudeforce.htm&type=5) in Salesforce Help.

Every skill respects each user's Salesforce permissions. Skills that create or update records need write access on the Salesforce connection, and admins control which actions Claude can take. If writes are blocked, read workflows still work, and skills that change records provide manual guidance where possible.

## Design Principles

- **Use existing access, and change records only on your request.** Read-only skills don't create or change Salesforce records. Most skills that change records show you the change and ask you to confirm first. There are exceptions. In B2B Commerce, changing a quote's merchant-side status (Draft, In Review, Approved, or Rejected) applies on your request without a separate confirmation, and Claude re-reads the record after each write to show you the result.

- **Draft before sending, except auto-send cadence steps.** Outreach and follow-up emails are created as drafts for you to review. The exception is a cadence that you build with an auto-send email step. Once the cadence is active, that step sends its template automatically to every enrolled prospect without further review.

- **Honor opt-outs for outreach.** Skills that draft or send outreach don't bypass Salesforce's opt-out handling. Salesforce's unsubscribe handling applies, and you remain responsible for sending only to people you are allowed to contact. Don't contact records marked as opted out or do-not-contact.

- **Keep people in the loop on people decisions.** Team pipeline and win-loss outputs show team totals, deals and per-rep amounts in alphabetical order. They don't rate or rank individuals. A manager should review these outputs before acting on them, and should tell reps when AI informs a decision about them.

- **Stay grounded in records.** Skills link to the Salesforce records they discuss and keep the values they query.

- **Work with your Salesforce configuration.** Skills use your org's objects, fields, stages, and permissions.

- **Keep going when optional context is missing.** If a transcript or optional service isn't available, the skill asks for what's missing. Otherwise, it continues with the Salesforce context it has and tells you what's limited.

## Customizing

The Salesforce plugin gives you a shared foundation to adapt to your teams. Add org-specific context through Claude instructions, such as customer profiles, qualification frameworks, competitors, and preferred writing style. For deeper changes, tailor individual skill files. See [SETUP.md](SETUP.md) for configuration guidance.
