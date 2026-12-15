# Use cases: Administrator (DRAFT)

*Author: Seray · 2 Dec 2026 · Status: draft for team review. Language: English (report language).*
*Based on section 2.7 of the approved proposal: the Administrator manages user accounts and role assignments, rules and the system configuration. Roles are defined independently; in small-scale use one person may hold several roles. All use cases require login (FR-37).*

## Administrator

![Administrator](04_administrator.png)

**Use cases in this diagram**

- **UC-11 Manage users and roles:** create accounts and assign roles.
- **UC-12 Configure system and rules:** manage the rules and the system configuration.

### UC-11 Manage users and roles

| Field | Description |
|---|---|
| Actor | Administrator |
| Goal | Give each person an account with the right roles. |
| Preconditions | The administrator is logged in. |
| Trigger | A new team member needs access, or a role must change. |
| Main flow | 1. The administrator opens user management. 2. The administrator creates an account. 3. The administrator assigns one or more roles (for example teacher/researcher and content reviewer). 4. The system saves the account; the roles take effect at the next login. |
| Alternative flows | 2a. The administrator edits an existing account's roles. 2b. The administrator deactivates an account. |
| Error flows | 2c. The user name already exists: the system asks for another one. |
| Postconditions | The account exists with its roles. A person with both teacher and reviewer roles still cannot approve their own uploads (FR-11). |
| Notes | Passwords are stored as salted hashes and authorisation is checked on the server side (NFR-12). |
| Requirements | FR-30, FR-37, FR-11, NFR-12 |

### UC-12 Configure system and rules

| Field | Description |
|---|---|
| Actor | Administrator |
| Goal | Keep the rules and the system configuration correct. |
| Preconditions | The administrator is logged in. |
| Trigger | A rule or a setting must change. |
| Main flow | 1. The administrator opens the rules and configuration. 2. The administrator changes a rule or a setting. 3. The system validates the change. 4. The system saves it and records who changed what and when. |
| Alternative flows | — |
| Error flows | 3a. The value is not valid: the system keeps the old value and shows the reason. |
| Postconditions | The new configuration is used by runs started afterwards; earlier experiment snapshots do not change (FR-12). |
| Requirements | FR-30, FR-12, NFR-12 |
