# All lists: entries on each list

Use this when the user asks about their actionable lists together without naming one, for example "how many entries are on each of our lists?". It is read-only: never call `dispatch(...)`. Reply in text, with no widget.

## Every number comes from a query

Never add, subtract or count rows yourself, even for a short list. Each number in the reply is a value one of the reads below returned. This covers the totals, the number of lists, each list's count, and any subtotal for a group of lists. When a number you would like to state has no read behind it, run the read for it below or leave the number out.

## 1. Read the lists, the totals and each list's count (one turn, in parallel)

These four reads don't depend on each other, so issue them in the same turn:
```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
  queryParams: { "q": "SELECT Id, Name, ObjectName FROM ActionableList ORDER BY Name LIMIT 100" })
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
  queryParams: { "q": "SELECT COUNT() FROM ActionableList" })
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
  queryParams: { "q": "SELECT COUNT() FROM ActionableListMember WHERE ActionableListId IN (SELECT Id FROM ActionableList)" })
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
  queryParams: { "q": "SELECT ActionableListId, COUNT(Id) n FROM ActionableListMember WHERE ActionableListId IN (SELECT Id FROM ActionableList) GROUP BY ActionableListId" })
```
The second read's `totalSize` is the number of lists. The third read's `totalSize` is the number of entries across all lists. When there are no lists, say so, offer to build one, and stop.

## 2. Match each list to its count

For each list from the first read, find the row of the fourth read whose `ActionableListId` is that list's `Id`, and copy that row's `n` as the list's count. Match by Id, never by position: the rows don't come back in the order of the first read. **A list with no row has 0 entries**, because the grouped read returns no row for an empty list. The fourth read can hold rows for lists past the first 100. Don't show them. Never take a count from `MemberCount`, which is often blank, and never say a list's saved count is stale or out of date: this view doesn't read it.

## 3. Totals for a group of lists (only when asked)

When the user asks about a group of lists, such as the lists whose names start with "Q4" or only the Contact lists, read that group's counts from Salesforce. Issue both reads in the same turn:
```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
  queryParams: { "q": "SELECT COUNT() FROM ActionableList WHERE <listFilter>" })
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
  queryParams: { "q": "SELECT COUNT() FROM ActionableListMember WHERE ActionableListId IN (SELECT Id FROM ActionableList WHERE <listFilter>)" })
```
The first is the number of lists in the group, and the second is the number of entries on them. Don't volunteer a subtotal the user didn't ask for.

Write `<listFilter>` on `ActionableList` fields, such as `Name LIKE 'Q4%'` or `ObjectName = 'Contact'`. Escape it as the Rules say, and never put a non-ASCII character in it: replace each one with a bare `_` in a `LIKE` value, so "Q4 —" becomes `Name LIKE 'Q4 _%'`.

## 4. Reply

Lead with one line naming the number of lists and the number of entries, from step 1. Then show one table in the order of the first read (by name). When the user asks about size, such as "which lists are biggest?" or "our smallest lists", sort the table by Entries instead, largest first, and keep name order between lists with the same count:

| List | Object | Entries |
| --- | --- | --- |

- **List** is the list Name, linked inline: `[<Name>](https://[instanceUrl]/lightning/r/ActionableList/<Id>/view)`. `[instanceUrl]` is the host of any dispatch response `url`.
- **Object** is the target object's label ("Contact", "Lead").
- **Entries** is the count from step 2.

When there are more than 100 lists, the table shows the first 100 by name. Say how many lists there are in total, from step 1. If the table is sorted by size, also say the ranking covers only those first 100 lists by name, so a bigger or smaller list may be missing from it.

Call them "entries", not "people" or "contacts". The same record can be on more than one list, so the total counts each list's entries, not distinct people.

Offer to open any one list: its review (steps 2–4 of the skill) shows each entry's status and last update.
