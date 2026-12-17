# Friend Space integration

Base: r1.6-verified-release at ac9f5f1d0eaad78a3f2f5860bb6a5575e719f2b3.
Original donor: [friend-space-main.zip](https://drive.google.com/file/d/1IZifMmPyKcNA9bCoBBeDtHHiyMP6szug/view).
Archive commit dc4011841a9565b06b3c1bddd640b30efddbaa5e; SHA-256 5cad66744a6c00e42a8396d4eead091ea574b91158927b99216f6fd6d84dd4b3.
Original remains in Drive, unchanged. Its configuration includes credentials and signing material; do not publish or reuse them. No license file was found in the archive. This integration is a new native adaptation of the observed workflows, not a bundled copy or execution of the original Next.js/MongoDB/Socket.IO application.

## Open
Start the existing application on 127.0.0.1, open Network, expand Friend Space. Choose a local resident and another resident. Send an invitation, switch to the intended recipient's local record, and accept or decline. Accepted pairs can exchange messages. The panel polls while visible every three seconds; manual refresh also works. Conversations use the existing SQLite database with two additive tables; up to the latest 200 messages display. Groups continue through the existing Daily > Pods workflow; no duplicate group tables were introduced.

## Boundaries
The existing application has no production authentication. Local actor selection is not proof of identity. The new API restricts direct access to loopback and local hostnames, rejects a mismatched Origin and requires a custom header on writes. This does not make a reverse proxy or shared machine safe: do not expose it on a network or share the database. No external service, model, password, signing key, MongoDB or Socket.IO dependency is needed. Typing indicators, calls, remote multi-user identity, original client execution and push notifications are not implemented by this adapter.
## Verification
Run from repository root:
    python3 -m pytest -q tests/test_friend_space.py
    node --check src/friend-space.js
    python3 -m pytest -q tests
The tests are added but their execution and full browser regression have not been verified in the editing session.
