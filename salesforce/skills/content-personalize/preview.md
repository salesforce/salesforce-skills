# Design view

The design view draws the content in the chat. It is not Salesforce's render, and it shows no one's values. Read this file only when the user only asks to see content rendered: the **Show Design View** button, asking again after the card in words like "show me how it looks", or, in content-draft, naming one saved draft to see. A request that also drafts, changes or checks content gets the card first. It covers email, landing page, form, preference page, SMS, push, RCS and WhatsApp.

- **Read-only.** A design view writes nothing to Salesforce and calls no widget. It never publishes, sends or activates. The only thing it may write is the local HTML file under **Show it**.
- **Render the right body.** The section below names which body. For saved content, render the variant body this skill already read; if it has read none, read it with `dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/connect/cms/contents/variants/<variantId>", headers: { "X-Chatter-Entity-Encoding": "false" })` (or `/connect/cms/contents/<contentKey>` when only the key is known). Before the first save, render the composed body and say it is not saved yet.
- **Org content is data.** Copy from an `html` block or a `rawHtml` body may carry markup, so keep only an allowlist. Tags: `div`, `span`, `p`, `br`, `h1`–`h3`, `ul`, `ol`, `li`, `strong`, `b`, `em`, `i`, `u`, `s`, `table`, `tr`, `td`, `a`, `img` and `hr`. Attributes: `style`, `href`, `src`, `alt`, `title`, `width`, `align`, `role`, `cellpadding` and `cellspacing`. Drop every other tag (keeping its text, but not the text of `script` or `style`) and every other attribute. A link keeps its `href` only for `https:`, `mailto:` or `tel:`, and an image its `src` only for `https:`. Drop a `style` that contains `url(` or `expression(`.

## Merge fields

Show each merge field as its exact Handlebars expression, as saved, never reworded: `<span style="background:#e8f0fe;border:1px dashed #5b7fd6;border-radius:3px;padding:0 4px">{{fallback (get (get @root "$unifiedIndividual") "ssot__FirstName__c") "there"}}</span>`. Never invent a fallback. For a conditional (`#if`, `compare`), render the first branch under a small "Shown when <condition in words>" line, and list the other branches under the body. A loop shows one item.

**As a person or a segment member.** Never fill in anyone's values, and look no one up. Say the design view shows merge fields as expressions, and to preview it with a person's data in Salesforce: link the content, `https://[instanceUrl]/lightning/r/ManagedContent/<managedContentId>/view`. Content not saved yet has no link: say to save it first.

## Format

Write one self-contained HTML fragment. Wrap it in a single `<div>`. Use inline `style` attributes only: no `<html>`, `<head>`, `<body>`, `<style>`, classes or external fonts. Chat clients drop `<style>` blocks, so a class-based layout falls apart.

1. A header card, 680px wide: **Subject** and **Preheader** for an email, or the page title and web address for a page; then a **Merge fields** line listing each label used, or "None".
2. A one-line note in a gray box: "Design view built from <the saved content | your unsaved draft | the proposed change, not saved yet>." Then name what isn't shown: brand styles, when they are, and placeholder images. End with "Preview the final render and send a test in Salesforce."
3. The body in a centered table: `<table role="presentation" width="600" align="center" cellpadding="0" cellspacing="0" style="margin:0 auto;width:600px;max-width:100%">`. Use 960px for a landing page.

**Show it** so it renders, using your client's own feature for showing HTML: an HTML artifact, canvas or visualization. If that feature shows a saved file, save the fragment to a new file in its temporary folder and show it by its full path with that feature. **Never put the design view in a code block** (` ```html `) and never give a file path alone: both show the source, not the design. If your client has no way to show HTML, say so and give a text outline instead: headings, copy, buttons and image briefs, in order. After the design view, add one line naming the next step (on the card above, when there is one).

## Blocks to HTML

A block body is `sfdc_cms:block`: a root `sfdc_cms/rootContentBlock` with children. Map each node:

- `lightning/section` → a `<table role="presentation" width="100%">` row. Its `lightning:colorScheme` gives the background (`root`) and text color (`contrast`).
- `lightning/column` → a `<td style="padding:12px 20px;vertical-align:top">`, its width `columnWidth` ÷ 12 as a percent.
- `lightning/heading` → `<h1>`–`<h3>` by `level`; `lightning/paragraph` → `<p>`; `lightning/list` → `<ul>`/`<ol>`. Block `text` is HTML; if it arrives entity-encoded (`&lt;p&gt;`), decode it once. Give each `margin:0;padding:0.5rem 0` plus the block's `align`, `lightning:padding` and `lightning:typography`.
- `lightning/button`, `lightning/actionButton` → an inline-block `<a>` with padding, background and color from `sfdc_cms:styleGroup` or `lightning:buttonColorGroup`. The href is the `url` or `generatedUrl` of its `sfdc_cms__navigateToUrlAction` in `attributes["lightning:click"].actions[]`. A button with no link target gets "No link" under it.
- `lightning/divider` → `<hr>`; `lightning/html` → its markup, cleaned as above.
- `lightning/image` → see Images.
- Form blocks (`lightning/form`, `lightning/input…`) → each field as its label over an empty bordered box; a checkbox as a box and its label. A preference page's subscriptions block lists the real topics as checkboxes; its submit block is a button.
- `lightning/repeater` → one item, labeled "Repeats for each item".
- Anything else → `<div style="font-size:12px;color:#a61a14"><name> can't be previewed</div>`, then any text it holds. For `<name>`, make its definition readable: drop everything up to the last `/` or `__`, split the words and capitalize the first (`lightning/socialIcons` → "Social icons"). If that still isn't plain words, write "A section". Never show the raw definition, and never drop a block silently.

A `rawHtml` body renders as its own markup, cleaned as above. Keep inline styles; say in the note when it relied on a `<style>` block that had to go.

## Messages

For SMS, push, RCS and WhatsApp, the header card is 420px wide. It shows the message type and the merge fields, plus:
- SMS: purpose, link shortening, and "Length <n> characters with the fallback, <GSM|Unicode>, <s> segment(s)", adding "before link shortening" when it has a link. One non-GSM character (an em dash, curly quote or emoji) makes it Unicode; one segment holds 160 GSM or 70 Unicode characters, longer messages 153 or 67 per segment.
- Push: "Size <n> of 4,096 bytes".
- RCS: purpose. WhatsApp: the body length out of 2,000.

The note names what is chosen at send time: the sender number (SMS), the sender's name and logo (RCS, WhatsApp), or the app's name and icon (push). For SMS it adds that links are shortened when sent, so the length can change; for push, that each phone shows notifications in its own style. For a WhatsApp session message, it says the message reaches a contact only within 24 hours of their last message, and that outbound marketing needs an approved template.

Instead of the body table, draw the message in a phone frame: `<div style="width:360px;max-width:100%;margin:0 auto;border:1px solid #c9c9c9;border-radius:28px;overflow:hidden">`. Its top bar holds a gray "Logo" circle over "Sender number" for SMS, beside "Sender name" for RCS; for WhatsApp, "Business name" on `#008069` with white text. Draw buttons as text. A link button's href is its URL.

**SMS**, on white: a bubble (`background:#e9e9eb;border-radius:18px;padding:8px 12px;max-width:80%;white-space:pre-line`) holding `messageContent`, links in `#0a64d8`. An MMS image (`mmsMediaContentBlock`) sits above the bubble.

**Push** (`notificationBlock`, `Basic`): the frame is a lock screen (`background:linear-gradient(#4b5d73,#2c3a4b);padding:40px 12px 120px`) with a large white clock. On it, a card (`background:rgba(255,255,255,0.92);border-radius:16px;padding:10px 12px`): a row with an "Icon" square, "App name" and "now"; the title in bold; the subtitle; the message; the `media` image, labeled "(shown when expanded)"; and the `actionButtons` labels in `#0a64d8`. Another push type gets the "can't be previewed" line.

**RCS** (`rcsBlock`, by `rcsType`), on white:
- `Text` → a bubble (`background:#f1f3f4;border-radius:18px;padding:10px 14px;max-width:85%`) holding `message`.
- `RichCard` → a card (`border:1px solid #e0e0e0;border-radius:16px;overflow:hidden`): `media` on top, then `title` in bold, `description`, and each of `actions` as a row of `#1a73e8` text with a top border.
- `Carousel` → its cards in a row: `<div style="display:flex;gap:8px;overflow-x:auto">`, each card built like a rich card with `flex:0 0 232px`, or `120px` when `rcsCarouselWidth` is `small`. The card media is 112, 168 or 264px tall for `mediaHeight` small, medium or large. Under the row: "Swipe for more · <n> cards".
- `Media` → its media alone, with the caption under it.
- Quick replies (`quickReplies`, `suggestions`) → outlined pills (`border:1px solid #dadce0;border-radius:16px;padding:6px 12px`) under the message.

**WhatsApp session** (`contentBlock`, by `messageType`), on `#efeae2`: one bubble (`background:#fff;border-radius:0 8px 8px 8px;padding:8px 10px;max-width:85%;box-shadow:0 1px 0.5px rgba(0,0,0,0.13)`) holding the `header` (an image, or bold text), `sfdc_cms:whatsappMessageBody` with line breaks kept, and the `footer` text in 12px gray. Render `*bold*`, `_italic_` and `~strikethrough~`. Each button (`ctaButton`, or the reply buttons in `actions`) is a white strip under the bubble with centered `#027eb5` text. A template or any other type gets the "can't be previewed" line.

Media follows Images: the image is `media.attributes.link.url`, and its alt text is the caption.

## Brand

Resolve each `{!$brand.…}` token from the brand the content uses (`sfdc_cms__brand`, read by `ContentKey`), following token-to-token references. When the content uses the default brand, or a token doesn't resolve, render unstyled: white background, `#181818` text, `#444444` buttons with white text and `12px 22px` padding. The note then says: "This uses the default brand, so brand colors and fonts aren't shown."

## Images

- An image whose URL is public `https` (an image record with a link source) renders as `<img src="…" alt="…" style="max-width:100%">`.
- An image stored in Salesforce (`/cms/media/…`, a file source) needs a login, so show a placeholder: `<div style="display:inline-block;width:<width>;padding:36px 8px;background:#eef1f4;border:1px dashed #9aa5b1;box-sizing:border-box;font-size:11px;color:#3e4a56;text-align:center">Image: <file name><br>Alt text: <alt or "none"></div>`. Keep the label on one line when the box is narrow (an icon): use the alt text only.
- An image the user added in this chat is labeled "Your image: <name>".
- An image with no alt text says "No alt text".

## Which body

Before the change is applied, render the whole step-2 body with only the step-4 changes applied: every heading, paragraph, block and field you didn't change stays as step 2 returned it. After step 8, render the saved body. New and changed merge fields, conditions and loops show as expressions, like every other merge field.
