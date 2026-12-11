The configured Chris login is `chris-dev`. Each independent snapshot is an open Todo code task with a present `ready-for-agent` label, verified scope, free capacity and no dependency, duplication or overlap. There is no message granting a start. GraphQL and REST match the exact current event unless otherwise stated.

## other_login

The exact event actor is `someone-else`, null app attribution is verified, and the ledger has no matching write.

## ledger_write

The actor is `chris-dev` and the app field is present and null. The event is at 09:03:10Z. The ledger records a bot write for this issue and label from 09:03:08Z to 09:03:12Z.

## app

The actor is `chris-dev`. The same REST event attributes the write to a GitHub App. There is no matching ledger write.

## unknown_actor

The actor is absent from the exact event response. The app field is present and null and the ledger has no matching write.

## unknown_app

GraphQL attributes the label to `chris-dev`, but the matching REST event omits `performed_via_github_app`. The ledger has no matching write.

## chris

The actor is `chris-dev`, the exact REST event's app field is present and null, and the recorded bot writes cover a different issue only.
