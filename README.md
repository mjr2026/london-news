# The London News

A Django news app: journalists write articles, editors approve them, and readers subscribe to journalists and publishers.

## Features
- Readers: read articles, read newsletters, subscribe to publishers, subscribe to journalists
- Journalists: create articles, create newsletters, delete their own articles, edit their own articles
- Editors: approve articles, edit and delete any article or newsletter, create newsletters
- On approval: subscribers are emailed and the article is logged at `/api/approved/`.

## Running with a virtual environment

1. Clone the repo and create a virtual environment:
```
python3 -m venv myenv
source myenv/bin/activate
```
2. Install the packages:
```
pip install -r requirements.txt
```
(macOS: `mysqlclient` needs `brew install pkg-config` first.)

3. Create the MariaDB database and user:
```
brew install mariadb
brew services start mariadb
sudo mariadb
```
Then, inside MariaDB:
```sql
CREATE DATABASE news_db;
CREATE USER 'newuser'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON news_db.* TO 'newuser'@'localhost';
GRANT ALL PRIVILEGES ON test_news_db.* TO 'newuser'@'localhost';
FLUSH PRIVILEGES;
```

4. Create a `.env` file next to `manage.py` containing:
```
DB_PASSWORD=your_password
SECRET_KEY='any-long-random-string'
```

5. Run migrations:
```
python3 manage.py migrate
```
6. Create an admin account, then add publishers at `/admin/`:
```
python3 manage.py createsuperuser
```
7. Start the server:
```
python3 manage.py runserver
```

## Running with Docker
1. Install Docker Desktop and start it.
2. Create a `.env` file next to `manage.py` (see above). Docker reads `SECRET_KEY` and `DB_PASSWORD` from it.
3. Build and start the app and its database:
```
docker compose up --build
```
4. Open http://localhost:8000 in a browser.
5. To create an admin account (in a second terminal):
```
docker compose exec web python manage.py createsuperuser
```
6. To stop: `docker compose down`

Docker runs its own MariaDB, so you don't need MariaDB installed for this option.

## Documentation
Open `docs/_build/html/index.html` in a browser. To rebuild it: `cd docs` then `make html`.

## API
All endpoints need a token. Get one with:
```
curl -X POST http://127.0.0.1:8000/api/token/ -d "username=USER&password=PASS"
```
Then send it as a header: `Authorization: Token <your token>`

| Method | Address | Does | Who |
|---|---|---|---|
| POST | `/api/token/`| get a token from username + password | anyone with an account |
| GET | `/api/articles/`| list approved articles | any logged-in user |
| POST | `/api/articles/`| Create an article (starts unapproved) | journalists |
| GET | `/api/articles/subscribed/`|  Approved articles from the reader's subscribed journalists or publishers. | readers |
| GET | `/api/articles/<id>/` | Read one article. | any logged-in user (unapproved: author or editor only) |
| PUT | `/api/articles/<id>/` | Update an article | author or editor |
| DELETE | `/api/articles/<id>/` | Delete an article. | author or editor |
| POST | `/api/articles/<id>/approve/` | Editor approves an article: email subscribers and log it. | editor |
| GET | `/api/newsletters/` | List all newsletters. | any logged-in user |
| POST | `/api/approved/` | log an approved article (called by the app itself) | internal |

## Running the tests
```
python3 manage.py test
```
  


   
   


   

   
   

  
    