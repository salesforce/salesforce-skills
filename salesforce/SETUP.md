# Salesforce Setup Guide

Set up the Salesforce plugin for your org and your users. A Salesforce admin completes a one-time setup, and then each user connects to Salesforce in Claude. For requirements, see [README.md](README.md). For full setup instructions, see [Set Up Salesforce in Claude](https://help.salesforce.com/s/articleView?id=platform.set_up_salesforce_in_claude.htm&type=5) in Salesforce Help.

## Admin Setup

A Salesforce admin completes these steps once for the org.

1. Turn on Salesforce in Claude in Salesforce Go.

2. Give the users who need access the required permissions.

3. Set up the connection between Claude and your Salesforce org.

4. Optional: Control which actions Claude can take.

5. Make the Salesforce plugin available to your users, and share the consumer key and consumer secret with the Claude owner, who enters them when adding the Salesforce connector.

## End User Setup

Each user completes these steps after the admin setup is done.

1. Make sure the Salesforce plugin is installed and turned on in Claude.

2. Sign in to the Salesforce connector. The Claude owner enters the consumer key and consumer secret from your admin when adding the connector.

## Move from the Beta Release

The generally available version uses a different Salesforce MCP server and a new way to connect, so your beta setup doesn't carry over.

1. Complete the setup for the generally available version.

2. Move your users to the new plugin and connection.

3. After everyone has moved, turn off the beta connection and uninstall the beta plugin.

The beta release keeps working for a limited time.

## Considerations

### Write Access

Skills that create or update records need write access on the Salesforce connection. Skills that change records ask you to confirm first. If writes are blocked, read workflows still work, and skills that change records provide manual guidance where possible.

### Optional Services

To use optional services, such as email or calendar, connect them separately in Claude. Core Salesforce workflows continue with the Salesforce context available to the signed-in user, whether or not other services are connected.

## Customizing

Add org-specific context through Claude instructions, such as customer profiles, qualification frameworks, competitors, and preferred writing style. For deeper changes, tailor individual skill files.
