## Buyer contact login read

Buyer contact login activity is a CRM read insights makes outside Data 360, beside the
[currency checks](currency.md) and the [store inventory location read](store-locations.md).
It answers when an account's buyer contacts last
signed in to the storefront; it is not purchase evidence and never classifies, filters
or ranks purchase risk.

1. Take the account's CRM Account Id from its Data 360 identity: the `ssot__Account__dlm`
   `ssot__Id__c` of an account whose data source is this connection's own Salesforce
   CRM org. Confirm it with `dispatch_readonly` GET `/services/data/<apiVersion>/query`
   and `SELECT Id, Name FROM Account WHERE Id = '<accountId>'`. No row, a different
   name, or an account sourced from another system leaves login activity unavailable;
   never search Account by name to find a substitute.
2. Read the account's active buyer users:

   ```
   dispatch_readonly(method: "GET",
            url: "/services/data/<apiVersion>/query",
            queryParams: {
              "q": "SELECT Contact.Name, LastLoginDate FROM User WHERE IsActive = true AND ContactId != null AND Contact.AccountId = '<accountId>' ORDER BY LastLoginDate DESC NULLS LAST, Contact.Name ASC LIMIT 25"
            })
   ```

   `<accountId>` is the confirmed 18-character Id, escaped as a SOQL string literal. Send
   only this read-only SELECT; no other User, Contact or Account query is allowed by this
   reference.
3. A null `LastLoginDate` is `Never logged in`. Zero rows means no active buyer user is
   visible to the caller, not that nobody can sign in. An access error on User leaves
   login activity unavailable. Login dates are live CRM values as of the request, not
   Data 360 history: label them with today's date, separate from the order data's as-of.
