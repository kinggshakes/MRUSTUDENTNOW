"""Student articles and homepage bulletin."""
import sqlite3
from contextlib import closing
from pathlib import Path
import streamlit as st
import accounts

from demo_articles import ARTICLES

try:
    from db_config import PUBLISHING_DB as DB_PATH
except ImportError:
    DB_PATH = Path(__file__).parent / 'data' / 'publishing.db'

DB_PATH = Path(DB_PATH)
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
CATEGORIES = ['Computer Science', 'Programming', 'Mathematics', 'Science', 'Business', 'Student Life', 'Career Development', 'Campus News', 'Automotive', 'Lifestyle', 'Other']


def connect():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute('''CREATE TABLE IF NOT EXISTS articles (
        id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
        category TEXT NOT NULL, summary TEXT NOT NULL, content TEXT NOT NULL,
        author TEXT NOT NULL, author_id TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')
    # Keep a separate seed ledger so edits and deletions are respected.
    with conn:
        conn.execute("CREATE TABLE IF NOT EXISTS demo_article_seeds (slug TEXT PRIMARY KEY)")
        for slug, title, category, summary, author, author_id, content in ARTICLES:
            # Repair only rows inserted with the previous incorrect field order.
            conn.execute("""UPDATE articles SET content=?, author=?, author_id=?
                WHERE title=? AND content=? AND author=? AND author_id=?""",
                (content.strip(), author, author_id, title, author, author_id, content))
            added = conn.execute("INSERT OR IGNORE INTO demo_article_seeds(slug) VALUES (?)", (slug,))
            if added.rowcount:
                existing = conn.execute("SELECT 1 FROM articles WHERE title=? AND author_id=?", (title, author_id)).fetchone()
                if not existing:
                    conn.execute("INSERT INTO articles(title,category,summary,content,author,author_id) VALUES (?,?,?,?,?,?)", (title, category, summary, content.strip(), author, author_id))
    return conn


def get_articles(limit=None):
    with closing(connect()) as conn:
        sql = 'SELECT * FROM articles ORDER BY id DESC'
        rows = conn.execute(sql if limit is None else sql + ' LIMIT ?', () if limit is None else (limit,))
        return [dict(row) for row in rows]


def latest_articles(limit=3):
    return get_articles(limit)


def article_card(article):
    with st.container(border=True, key=f"article_{article['id']}"):
        st.caption(article['category'])
        st.subheader(article['title'])
        st.caption(f"By {article['author']} · {article['created_at'][:10]}")
        st.write(article['summary'])
        with st.expander('Read article'):
            st.markdown(article['content'], unsafe_allow_html=False)


def browse_articles():
    selected = st.session_state.pop('selected_article', None)
    if selected is not None:
        article = next((a for a in get_articles() if a['id'] == selected), None)
        if article:
            with st.container(border=True):
                st.header(article['title'])
                st.caption(f"By {article['author']} · {article['category']}")
                st.markdown(article['content'], unsafe_allow_html=False)
    left, right = st.columns([2, 1])
    query = left.text_input('Search articles', key='pub_search').strip().lower()
    category = right.selectbox('Category', ['All'] + CATEGORIES, key='pub_category')
    articles = [a for a in get_articles() if (category == 'All' or a['category'] == category) and query in ' '.join(a[k] for k in ('title', 'summary', 'content', 'author')).lower()]
    if not articles:
        st.info('No articles found. Be the first to publish!')
    for article in articles:
        article_card(article)


def write_article(user):
    if not user:
        st.info('Sign in on My Account to publish an article.')
        return
    with st.form('publish_article', clear_on_submit=True):
        title = st.text_input('Title', max_chars=150)
        category = st.selectbox('Category', CATEGORIES)
        summary = st.text_area('Short description', max_chars=300)
        content = st.text_area('Article content (Markdown supported)', height=350, max_chars=50000)
        submitted = st.form_submit_button('Publish article', type='primary')
    if submitted:
        if not all(x.strip() for x in (title, summary, content)):
            st.error('Complete all article fields.')
            return
        with closing(connect()) as conn, conn:
            conn.execute('INSERT INTO articles (title, category, summary, content, author, author_id) VALUES (?, ?, ?, ?, ?, ?)', (title.strip(), category, summary.strip(), content.strip(), user.get('name') or user['username'], user['username']))
        st.session_state['article_notice'] = 'Article published successfully.'
        st.rerun()


def my_articles(user):
    if not user:
        st.info('Sign in to manage your articles.')
        return
    articles = [a for a in get_articles() if a['author_id'] == user['username']]
    if not articles:
        st.info('You have not published any articles yet.')
    for article in articles:
        with st.expander(article['title']):
            with st.form(f"edit_article_{article['id']}"):
                title = st.text_input('Title', article['title'], max_chars=150)
                category = st.selectbox('Category', CATEGORIES, index=CATEGORIES.index(article['category']) if article['category'] in CATEGORIES else 0)
                summary = st.text_area('Summary', article['summary'], max_chars=300)
                content = st.text_area('Content', article['content'], height=250, max_chars=50000)
                save = st.form_submit_button('Save changes')
            if save:
                if not all(x.strip() for x in (title, summary, content)):
                    st.error('Complete all fields.')
                else:
                    with closing(connect()) as conn, conn:
                        conn.execute('UPDATE articles SET title=?, category=?, summary=?, content=? WHERE id=? AND author_id=?', (title.strip(), category, summary.strip(), content.strip(), article['id'], user['username']))
                    st.rerun()
            confirm = st.checkbox('Confirm deletion', key=f"confirm_article_{article['id']}")
            if st.button('Delete article', key=f"delete_article_{article['id']}", disabled=not confirm):
                with closing(connect()) as conn, conn:
                    conn.execute('DELETE FROM articles WHERE id=? AND author_id=?', (article['id'], user['username']))
                st.rerun()


def render():
    st.title('Publishing Platform')
    st.caption('Share tutorials, study guides and campus news with the student community.')
    notice = st.session_state.pop('article_notice', None)
    if notice:
        st.success(notice)
    user = accounts.current_session_user()
    browse, write, mine = st.tabs(['Explore Articles', 'Write Article', 'My Articles'])
    with browse:
        browse_articles()
    with write:
        write_article(user)
    with mine:
        my_articles(user)
