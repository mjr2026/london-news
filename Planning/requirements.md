# News Application - Requirements

## Functional requirements

### Accounts
- FR-1: A user can register and choose a role (reader, journalist or editor).
- FR-2: A user is added to the group that matches their role.
- FR-3: A user can log in and log out.

### Readers

- FR-4: A reader can view approved articles and newsletters.
- FR-5: A reader can subscribe to a publisher or a journalist.

### Journalists
- FR-6: A journalist can create, view, update and delete articles and newsletters.

### Editors
- FR-7: An editor can view, update and delete articles and newsletters.
- FR-8: An editor can approve an article.
- FR-9: When an article is approved, it is emailed to subscribers.
- FR-10: When an article is approved, it is POSTed to `/api/approved/`.

### API
- FR-11: The API lists all approved articles.
- FR-12: The API lists articles from the publishers and journalists the reader subscribes to.
- FR-13: A client gets a token-based authentication to use the API.

## Non-functional requirements
- NFR-1: The database is in MariaDB.
- NFR-2: Code follows PEP 8.
- NFR-3: Secrets are kept in `.env`.
- NFR-4: The app doesn't crash if email or the API call fails. 

## Access table

| Action | Guest | Reader | Journalist | Editor |
|---|---|---|---|---|
| View approved articles | A | A | A | A |
| View newsletters | A | A | A | A |
| Subscribe | NA | A | NA | NA |
| Create article | NA | NA | A | NA |
| Create newsletter | NA | NA | A | A |
| Edit / delete article / newsletter | NA | NA | A (own only) | A |
| Approve article | NA | NA | NA | A |
| See unapproved article | NA | NA | A (their own) | A |

##  Design Decisions
- DD-1: editors can create newsletters but not articles because the brief allows both readings. 
- DD-2: `/api/approved/` accepts unauthenticated POSTs. It only logs data, and the only caller is our own approval view.
- DD-3: Approval logic lives in the view (Option 2, no signals), so the whole flow can be read in one place.

## Database Design

| Table | Fields | Links | 
|---|---|---|
| User (custom) | username, email, password, role | M2M -> Publisher (subscribed publishers), M2M -> User (subscribed journalists) |
| Publisher | name | M2M -> User (editors), M2M -> User (journalists) | 
| Article | title, content, created_at, approved | FK -> User (author), FK -> Publisher (optional) |
| Newsletter | title, description, created_at | FK -> User (author), M2M -> Article (articles) |


FK = ForeignKey (one-to-many). M2M = ManyToManyField (many-to-many)

## UI layout

| Page | Address | Shows | Who |
|---|---|---|--|
| Home | `/` | list of approved articles | everyone |
| Article detail | `/articles/<id>/` | title, content, author, publisher, date | everyone |
| Newsletters | `/newsletters/` | list of newsletters | everyone |
| Newsletter detail | `/newsletters/<id>/` | title, description, author, articles | everyone |
| Register / Log in | `/register/`, `/accounts/login/` | forms | guests |
| Subscribe | `/subscribe/` | buttons to follow a publisher or journalist | readers |
| My articles | `/my-articles/` | list of journalist's own articles with either status: approved/waiting | journalists |
| Article form | `/articles/new/`, `/articles/<id>/edit/` | create / edit form | journalists (editors edit) |
| Newsletter form | `/newsletters/new/`, `/newsletters/<id>/edit/` | form for writing newsletters | journalists, editors |
| Approval queue | `/approve/` | list of unapproved articles, each with an Approve button | editors |

