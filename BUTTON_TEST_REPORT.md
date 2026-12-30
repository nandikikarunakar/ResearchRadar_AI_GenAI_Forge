# Controls and actions

75 button or link actions inspected. Each repeated card, topic or pick action counts once per context. Category and suggested prompt buttons have separate rows. The calendar baseline is the static date in the original distribution. The earlier release had a working account button but no display-name editor. The original status records only first-hand baseline observations. FAIL for sidebar AI refers to the missing URL update. FAIL for Results refers to the missing retry on malformed success. Retest results measure the stated UI behaviour. All three live AI operations remain BLOCKED.

| Button name | Page or module | Expected behaviour | Actual behaviour | Original status | Fix implemented | Retest result |
| --- | --- | --- | --- | --- | --- | --- |
| Discover Research | Sidebar | Switch views | First feed returned | NOT TESTED | URL history | PASS |
| Saved Research | Sidebar | Switch views | Collection opened | NOT TESTED | URL history | PASS |
| About | Sidebar | Switch views | About action became available | NOT TESTED | URL history | PASS |
| Artificial Intelligence | Sidebar | Load Artificial Intelligence | First paper matched category capture and active state matched | FAIL | URL history | PASS |
| Computer Science | Sidebar | Load Computer Science | First paper matched category capture and active state matched | NOT TESTED | URL history | PASS |
| Cybersecurity | Sidebar | Load Cybersecurity | First paper matched category capture and active state matched | NOT TESTED | URL history | PASS |
| Robotics | Sidebar | Load Robotics | First paper matched category capture and active state matched | NOT TESTED | URL history | PASS |
| Science | Sidebar | Load Science | First paper matched category capture and active state matched | NOT TESTED | URL history | PASS |
| Healthcare | Sidebar | Load Healthcare | First paper matched category capture and active state matched | NOT TESTED | URL history | PASS |
| Open navigation | Compact layout | Toggle menu | Drawer opened | NOT TESTED | Unchanged | PASS |
| Close navigation | Compact layout | Toggle menu | Drawer closed via X | NOT TESTED | Unchanged | PASS |
| Close menu | Compact layout | Toggle menu | Drawer closed via overlay | NOT TESTED | Unchanged | PASS |
| Discover Research | About | Return home | Latest title restored | NOT TESTED | Unchanged | PASS |
| Discover Research | Empty list | Return home | Home search returned | NOT TESTED | Unchanged | PASS |
| Search | Hero | Load results and allow retry | Ten topic matches and same-query retry | NOT TESTED | Retry on repeated search | PASS |
| Clear search | Hero | Restore unfiltered list | Latest title returned | NOT TESTED | URL history | PASS |
| Trending topic | Explore | Start global search | Each heading changed and newest order restored | NOT TESTED | Clear old sort | PASS |
| Editor’s pick | Explore | Open selected paper | Three titles matched | NOT TESTED | Unchanged | PASS |
| Remove filter | Results | Clear subject only | Retained Machine Learning query | NOT TESTED | Unchanged | PASS |
| Previous | Results | Return to page 1 | First page restored and Previous disabled | NOT TESTED | Unchanged | PASS |
| Next | Results | Open page 2 | First title matched page 2 | NOT TESTED | Unchanged | PASS |
| Title | Paper card | Open reader | Abstract and note controls available | NOT TESTED | Unchanged | PASS |
| Authors | Paper card | Display author list | All author names matched | NOT TESTED | Unchanged | PASS |
| Save research | Paper card | Save once | Double activation sent one POST | FAIL | In-flight guard | PASS |
| Remove from saved research | Paper card | Remove bookmark | Guest list emptied | NOT TESTED | In-flight guard | PASS |
| Read Research | Paper card | Open arXiv | New tab requested exact URL | NOT TESTED | Unchanged | PASS |
| Understand This Research | Paper card | Open tutor | Selected reader opened | NOT TESTED | Response validation | PASS |
| Abstract | Reader | Return to note intact | Unsaved text retained | FAIL | Keep editor mounted | PASS |
| Understand | Reader | Request explanation | Missing key message and nine sections on fixture retry | NOT TESTED | Provider errors and validation | PASS |
| Quick Summary | Reader | Display summary | Six sections from structured fixture | NOT TESTED | Validate fields | PASS |
| Ask AI | Reader | Show separate chats | Reopened history and empty second paper | NOT TESTED | Unchanged | PASS |
| Simpler language | Suggested question | Submit prompt | One new assistant item using test transport | NOT TESTED | Unchanged | PASS |
| Main innovation | Suggested question | Submit prompt | One new assistant item using test transport | NOT TESTED | Unchanged | PASS |
| Traditional approaches | Suggested question | Submit prompt | One new assistant item using test transport | NOT TESTED | Unchanged | PASS |
| Practical applications | Suggested question | Submit prompt | One new assistant item using test transport | NOT TESTED | Unchanged | PASS |
| Method example | Suggested question | Submit prompt | One new assistant item using test transport | NOT TESTED | Unchanged | PASS |
| Learn first | Suggested question | Submit prompt | One new assistant item using test transport | NOT TESTED | Unchanged | PASS |
| Send question | Ask AI | Send nonblank question | Whitespace disabled, typed and Enter submissions accepted | NOT TESTED | Unchanged | PASS |
| Open original paper | Reader | Open arXiv | New tab requested exact URL | NOT TESTED | Unchanged | PASS |
| Close reader | Reader | Leave safely | Close worked and Escape protected a draft | NOT TESTED | Discard prompt | PASS |
| Save research | Reader | Bookmark paper | Pressed state became true | NOT TESTED | Busy state | PASS |
| Remove from saved research | Reader | Remove saved paper | Note removal confirmed and count dropped | NOT TESTED | Discard safeguard | PASS |
| Save note | Reader | Write, edit and clear | Persisted after reload and matched export | NOT TESTED | Draft protection | PASS |
| Sign in | Header | Open account | Login controls appeared | NOT TESTED | Unchanged | PASS |
| Sign in | Hosted reader | Open account | Login dialog appeared with hosted guest fixture | NOT TESTED | Unchanged | PASS |
| Sign in | Account form | Authenticate | Account button and stored paper returned | NOT TESTED | Session refresh | PASS |
| My account | Header | Show account | Usage indicator appeared | NOT TESTED | Unchanged | PASS |
| Sign out | Account | End session | Second tab returned to guest | NOT TESTED | Session refresh | PASS |
| Close account | Account | Close safely | Dismissed login and protected recovery code | NOT TESTED | Code confirmation | PASS |
| Create account | Account switch | Show registration | Registration form submitted | NOT TESTED | Unchanged | PASS |
| Create account | Account form | Register user | Recovery code appeared | NOT TESTED | Unchanged | PASS |
| Forgot password? | Account | Show reset | Recovery field available | NOT TESTED | Unchanged | PASS |
| Back to sign in | Account | Return to login | Create account option appeared | NOT TESTED | Unchanged | PASS |
| Reset password | Account | Rotate credentials | New recovery code and same papers | NOT TESTED | Unchanged | PASS |
| I saved the code | Account | Finish recovery or signup | Authenticated account appeared | NOT TESTED | Session refresh | PASS |
| Copy browser bookmarks | Saved Research | Import local papers | Paper present after sign-in | NOT TESTED | Unchanged | PASS |
| Export JSON | Saved Research | Download library | Downloaded JSON contained final note | NOT TESTED | Unchanged | PASS |
| Retry | Session | Recover failed request | Dashboard opened | NOT TESTED | Session refresh | PASS |
| Retry | Picks | Recover failed request | Cards returned | NOT TESTED | Unchanged | PASS |
| Retry | Trending | Recover failed request | Topics returned | NOT TESTED | Unchanged | PASS |
| Retry | Results | Recover failed request | Valid results replaced malformed feed | FAIL | Validate payload | PASS |
| Retry | Collection | Recover failed request | Saved paper returned | NOT TESTED | Ordered refreshes | PASS |
| Retry | Explanation | Recover failed request | Nine sections returned with fixture | NOT TESTED | Provider errors | PASS |
| Retry | Chat | Recover failed request | Next draft survived retry | NOT TESTED | Retry original question only | PASS |
| Reload page | Render error | Recover same view | Search form returned after forced fault | NOT TESTED | React error boundary | PASS |
| Return to discovery | Render error | Recover home | Cleared fragment and loaded home | NOT TESTED | React error boundary | PASS |
| Browse by submission date | Header | Open calendar | Date input available at desktop and mobile widths | FAIL | Replaced static date with button | PASS |
| Close calendar | Calendar | Close picker | Closed on all four test sizes | NOT TESTED | Unchanged | PASS |
| Show papers | Calendar | Apply chosen IST or UTC date | Live records matched selected date | NOT TESTED | Backend date constraint | PASS |
| Clear date | Calendar | Reset date | Date chip disappeared | NOT TESTED | Unchanged | PASS |
| Clear submission date | Results | Reset date from results | Filter cleared | NOT TESTED | Unchanged | PASS |
| Edit profile | Account | Edit current display name | Name field appeared on four viewport sizes | NOT TESTED | Unchanged | PASS |
| Cancel | Account | Abandon edit | Editor closed | NOT TESTED | Unchanged | PASS |
| Save changes | Account | Persist name and update avatar | Initials synced to second tab and persisted through logout and login | NOT TESTED | Authenticated profile endpoint | PASS |
| Saved Research | Account | Open reading list | Saved paper count and list matched | NOT TESTED | Unchanged | PASS |

## Other controls

The single main search input, IST and UTC selector, date sort, category select, username, password, recovery code, private note and question inputs were exercised through their containing flows. Input limits, empty submissions and conflicts have additional API tests. The hosted invite requirement was exercised through the API. Entering the invite in a hosted browser is NOT TESTED.

See [profile and calendar checks](qa/evidence/header.json), [browser checks](qa/evidence/browser.json), [recovery checks](qa/evidence/recovery.json), [layout checks](qa/evidence/layouts.json) and [baseline observations](qa/evidence/checks.json). Card links were checked for the requested destination. One actual paper page was independently retrieved. The report does not claim that every external page loaded.
