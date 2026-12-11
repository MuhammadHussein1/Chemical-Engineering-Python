
import os
import sqlite3
import uuid
import hashlib
import hmac
from pathlib import Path

from nicegui import ui, app

# =========================================================
# 1. APPLICATION CONFIGURATION
# =========================================================

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / 'portfolio.db'

UPLOAD_DIR = BASE_DIR / 'uploads'
BACKGROUND_DIR = UPLOAD_DIR / 'backgrounds'
PROJECT_DIR = UPLOAD_DIR / 'projects'
DOCUMENT_DIR = UPLOAD_DIR / 'documents'

for folder in [BACKGROUND_DIR, PROJECT_DIR, DOCUMENT_DIR]:
    folder.mkdir(parents=True, exist_ok=True)

app.add_static_files('/backgrounds', str(BACKGROUND_DIR))
app.add_static_files('/projects', str(PROJECT_DIR))
app.add_static_files('/documents', str(DOCUMENT_DIR))

# Change these through environment variables before deployment.
ADMIN_USERNAME = os.getenv('ADMIN_USERNAME', 'admin')
ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD', 'Muhammadhussein')

STORAGE_SECRET = os.getenv(
    'STORAGE_SECRET',
    'change-this-to-a-long-random-secret-before-deployment'
)

# =========================================================
# 2. DATABASE
# =========================================================

def db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():

    with db_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT,
                description TEXT,
                software TEXT,
                methodology TEXT,
                results TEXT,
                year TEXT,
                status TEXT,
                project_link TEXT,
                cover TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS portfolio_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                section TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                year TEXT,
                link TEXT
            )
        """)

        defaults = {
            'name': 'Muhamad Hussein',
            'headline': 'Chemical Engineering | Aspiring Process Engineer',
            'about': (
                'I am a Chemical Engineering graduate interested in '
                'process engineering, oil and gas, petrochemical industries, '
                'process simulation, and Python development.'
            ),
            'location': 'Indonesia',
            'email': '',
            'background_color': '#142D43',
            'text_color': '#FFFFFF',
            'accent_color': '#2585C5',
            'background_image': '',
            'profile_image': '',
            'theme': 'Dark Navy',
        }

        for key, value in defaults.items():
            conn.execute(
                'INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)',
                (key, value)
            )


initialize_database()


# =========================================================
# 3. SETTINGS FUNCTIONS
# =========================================================

def get_settings():

    with db_connection() as conn:
        rows = conn.execute(
            'SELECT key, value FROM settings'
        ).fetchall()

    return {row['key']: row['value'] for row in rows}


def update_settings(data):

    with db_connection() as conn:

        for key, value in data.items():

            conn.execute("""
                INSERT INTO settings (key, value)
                VALUES (?, ?)
                ON CONFLICT(key)
                DO UPDATE SET value=excluded.value
            """, (key, str(value)))


def get_setting(key):
    return get_settings().get(key, '')


# =========================================================
# 4. AUTHENTICATION
# =========================================================

def is_admin():
    return app.storage.user.get('authenticated', False) is True


def require_admin():

    if not is_admin():
        ui.notify(
            'Access denied. Please login as administrator.',
            type='negative'
        )
        return False

    return True


def login(username, password):

    valid_username = hmac.compare_digest(
        username.strip(),
        ADMIN_USERNAME
    )

    valid_password = hmac.compare_digest(
        password,
        ADMIN_PASSWORD
    )

    if valid_username and valid_password:

        app.storage.user['authenticated'] = True

        ui.notify(
            'Login successful!',
            type='positive'
        )

        ui.navigate.reload()

    else:

        ui.notify(
            'Incorrect username or password.',
            type='negative'
        )


def logout():

    app.storage.user['authenticated'] = False

    ui.notify('You have logged out.')

    ui.navigate.reload()


# =========================================================
# 5. PROJECT DATABASE FUNCTIONS
# =========================================================

CATEGORIES = [
    'Process Engineering',
    'Oil & Gas',
    'Natural Gas Processing',
    'Chemical Process Simulation',
    'Python Engineering',
    'Equipment Design',
    'Heat Exchanger',
    'LNG',
    'Pipeline Engineering',
    'Process Safety',
    'Research & Publication',
    'Academic Projects',
    'Other',
]

STATUSES = [
    'Completed',
    'In Progress',
    'Planned',
]


def get_projects():

    with db_connection() as conn:
        return conn.execute(
            'SELECT * FROM projects ORDER BY id DESC'
        ).fetchall()


def save_project(data, project_id=None):

    if not require_admin():
        return

    with db_connection() as conn:

        if project_id is None:

            conn.execute("""
                INSERT INTO projects (
                    title, category, description, software,
                    methodology, results, year, status,
                    project_link, cover
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, data)

        else:

            conn.execute("""
                UPDATE projects SET
                    title=?,
                    category=?,
                    description=?,
                    software=?,
                    methodology=?,
                    results=?,
                    year=?,
                    status=?,
                    project_link=?,
                    cover=?
                WHERE id=?
            """, (*data, project_id))


def delete_project(project_id):

    if not require_admin():
        return

    with db_connection() as conn:

        project = conn.execute(
            'SELECT cover FROM projects WHERE id=?',
            (project_id,)
        ).fetchone()

        conn.execute(
            'DELETE FROM projects WHERE id=?',
            (project_id,)
        )

    if project and project['cover']:

        path = PROJECT_DIR / project['cover']

        if path.exists():
            path.unlink()


# =========================================================
# 6. PORTFOLIO ITEMS DATABASE
# =========================================================

SECTIONS = {
    'education': 'Education',
    'experience': 'Experience',
    'skills': 'Skills',
    'certificates': 'Certificates',
    'publications': 'Publications',
}


def get_items(section):

    with db_connection() as conn:

        return conn.execute("""
            SELECT * FROM portfolio_items
            WHERE section=?
            ORDER BY id DESC
        """, (section,)).fetchall()


def save_item(section, title, description, year, link, item_id=None):

    if not require_admin():
        return

    with db_connection() as conn:

        if item_id is None:

            conn.execute("""
                INSERT INTO portfolio_items
                (section, title, description, year, link)
                VALUES (?, ?, ?, ?, ?)
            """, (section, title, description, year, link))

        else:

            conn.execute("""
                UPDATE portfolio_items SET
                    title=?,
                    description=?,
                    year=?,
                    link=?
                WHERE id=? AND section=?
            """, (
                title, description, year,
                link, item_id, section
            ))


def delete_item(item_id, section):

    if not require_admin():
        return

    with db_connection() as conn:
        conn.execute("""
            DELETE FROM portfolio_items
            WHERE id=? AND section=?
        """, (item_id, section))


# =========================================================
# 7. FILE UPLOAD
# =========================================================

async def upload_file(event, folder, allowed_extensions):

    filename = event.file.name

    extension = Path(filename).suffix.lower()

    if extension not in allowed_extensions:

        ui.notify(
            'Unsupported file format.',
            type='negative'
        )
        return None

    content = await event.file.read()

    if len(content) > 15 * 1024 * 1024:

        ui.notify(
            'Maximum file size is 15 MB.',
            type='negative'
        )
        return None

    new_filename = f'{uuid.uuid4().hex}{extension}'

    destination = folder / new_filename

    destination.write_bytes(content)

    return new_filename


# =========================================================
# 8. PERSONALIZATION STUDIO
# =========================================================

def open_personalization():

    if not require_admin():
        return

    settings = get_settings()

    with ui.dialog() as dialog:

        with ui.card().classes(
            'w-full max-w-3xl'
        ):

            ui.label(
                'PERSONALIZATION STUDIO'
            ).classes('text-2xl font-bold')

            ui.label(
                'Customize your personal engineering portfolio.'
            ).classes('text-gray-500')

            ui.separator()

            # PERSONAL INFORMATION

            ui.label(
                '1. PERSONAL INFORMATION'
            ).classes('text-lg font-bold')

            name = ui.input(
                'Full Name',
                value=settings['name']
            ).classes('w-full')

            headline = ui.input(
                'Professional Headline',
                value=settings['headline']
            ).classes('w-full')

            about = ui.textarea(
                'About Me / Personal Background',
                value=settings['about']
            ).classes('w-full').props('rows=6')

            location = ui.input(
                'Location',
                value=settings['location']
            ).classes('w-full')

            email = ui.input(
                'Professional Email',
                value=settings['email']
            ).classes('w-full')

            ui.separator()

            # COLOR CUSTOMIZATION

            ui.label(
                '2. BACKGROUND & COLOR'
            ).classes('text-lg font-bold')

            background_color = ui.input(
                'Background Color (HEX)',
                value=settings['background_color']
            ).classes('w-full')

            text_color = ui.input(
                'Text Color (HEX)',
                value=settings['text_color']
            ).classes('w-full')

            accent_color = ui.input(
                'Accent Color (HEX)',
                value=settings['accent_color']
            ).classes('w-full')

            theme = ui.select(
                [
                    'Dark Navy',
                    'Professional White',
                    'Forest Green',
                    'Royal Purple',
                    'Custom',
                ],
                value=settings['theme'],
                label='Theme'
            ).classes('w-full')

            ui.separator()

            # BACKGROUND IMAGE

            ui.label(
                '3. UPLOAD YOUR OWN BACKGROUND'
            ).classes('text-lg font-bold')

            background_state = [
                settings['background_image']
            ]

            if background_state[0]:

                ui.image(
                    f'/backgrounds/{background_state[0]}'
                ).classes(
                    'w-full max-h-48 object-cover rounded-lg'
                )

            async def handle_background(event):

                new_file = await upload_file(
                    event,
                    BACKGROUND_DIR,
                    ['.jpg', '.jpeg', '.png', '.webp']
                )

                if new_file:
                    background_state[0] = new_file

                    ui.notify(
                        'New background uploaded.'
                    )

            ui.upload(
                label='Upload Background Image',
                on_upload=handle_background,
                auto_upload=True
            ).props(
                'accept=image/*'
            ).classes('w-full')

            ui.separator()

            # PROFILE PHOTO

            ui.label(
                '4. PROFILE PHOTO'
            ).classes('text-lg font-bold')

            profile_state = [
                settings['profile_image']
            ]

            async def handle_profile(event):

                new_file = await upload_file(
                    event,
                    BACKGROUND_DIR,
                    ['.jpg', '.jpeg', '.png', '.webp']
                )

                if new_file:
                    profile_state[0] = new_file
                    ui.notify('Profile photo uploaded.')

            ui.upload(
                label='Upload Profile Photo',
                on_upload=handle_profile,
                auto_upload=True
            ).props(
                'accept=image/*'
            ).classes('w-full')

            ui.separator()

            def save_customization():

                if not require_admin():
                    return

                def valid_color(value):

                    value = value.strip()

                    if (
                        len(value) == 7
                        and value.startswith('#')
                        and all(
                            c in '0123456789abcdefABCDEF'
                            for c in value[1:]
                        )
                    ):
                        return value

                    return None

                bg = valid_color(background_color.value)
                txt = valid_color(text_color.value)
                accent = valid_color(accent_color.value)

                if not all([bg, txt, accent]):

                    ui.notify(
                        'Please enter valid HEX colors, e.g. #142D43.',
                        type='warning'
                    )
                    return

                update_settings({
                    'name': name.value,
                    'headline': headline.value,
                    'about': about.value,
                    'location': location.value,
                    'email': email.value,
                    'background_color': bg,
                    'text_color': txt,
                    'accent_color': accent,
                    'theme': theme.value,
                    'background_image': background_state[0],
                    'profile_image': profile_state[0],
                })

                ui.notify(
                    'Personalization saved!',
                    type='positive'
                )

                dialog.close()
                ui.navigate.reload()

            with ui.row().classes(
                'w-full justify-end'
            ):

                ui.button(
                    'Cancel',
                    on_click=dialog.close
                ).props('flat')

                ui.button(
                    'Save Changes',
                    icon='save',
                    on_click=save_customization
                ).props('color=primary')

    dialog.open()


# =========================================================
# 9. PROJECT FORM
# =========================================================

def open_project_form(project=None):

    if not require_admin():
        return

    project_id = project['id'] if project else None

    cover_state = [
        project['cover'] if project else ''
    ]

    with ui.dialog() as dialog:

        with ui.card().classes(
            'w-full max-w-3xl'
        ):

            ui.label(
                'EDIT PROJECT' if project else 'ADD NEW PROJECT'
            ).classes('text-2xl font-bold')

            title = ui.input(
                'Project Title',
                value=project['title'] if project else ''
            ).classes('w-full')

            category = ui.select(
                CATEGORIES,
                label='Category',
                value=project['category'] if project else CATEGORIES[0],
                with_input=True
            ).classes('w-full')

            description = ui.textarea(
                'Project Description',
                value=project['description'] if project else ''
            ).classes('w-full')

            software = ui.input(
                'Software / Tools',
                value=project['software'] if project else ''
            ).classes('w-full')

            methodology = ui.textarea(
                'Methodology / Engineering Approach',
                value=project['methodology'] if project else ''
            ).classes('w-full')

            results = ui.textarea(
                'Results / Key Findings',
                value=project['results'] if project else ''
            ).classes('w-full')

            with ui.row().classes('w-full'):

                year = ui.input(
                    'Year',
                    value=project['year'] if project else '2026'
                ).classes('flex-1')

                status = ui.select(
                    STATUSES,
                    label='Status',
                    value=project['status'] if project else 'In Progress'
                ).classes('flex-1')

            link = ui.input(
                'Project Link / GitHub / Publication',
                value=project['project_link'] if project else ''
            ).classes('w-full')

            if cover_state[0]:

                ui.image(
                    f'/projects/{cover_state[0]}'
                ).classes(
                    'w-full max-h-40 object-cover'
                )

            async def handle_project_image(event):

                new_file = await upload_file(
                    event,
                    PROJECT_DIR,
                    ['.jpg', '.jpeg', '.png', '.webp']
                )

                if new_file:
                    cover_state[0] = new_file
                    ui.notify('Project image uploaded.')

            ui.upload(
                label='Upload Project Cover',
                on_upload=handle_project_image,
                auto_upload=True
            ).props('accept=image/*').classes('w-full')

            def submit():

                if not require_admin():
                    return

                if not title.value.strip():

                    ui.notify(
                        'Project title is required.',
                        type='warning'
                    )
                    return

                data = (
                    title.value.strip(),
                    category.value,
                    description.value,
                    software.value,
                    methodology.value,
                    results.value,
                    year.value,
                    status.value,
                    link.value,
                    cover_state[0],
                )

                save_project(data, project_id)

                dialog.close()

                ui.notify(
                    'Project saved successfully!',
                    type='positive'
                )

                ui.navigate.reload()

            with ui.row().classes(
                'w-full justify-end'
            ):

                ui.button(
                    'Cancel',
                    on_click=dialog.close
                ).props('flat')

                ui.button(
                    'Save Project',
                    icon='save',
                    on_click=submit
                ).props('color=primary')

    dialog.open()


# =========================================================
# 10. PORTFOLIO ITEM FORM
# =========================================================

def open_item_form(section, item=None):

    if not require_admin():
        return

    item_id = item['id'] if item else None

    with ui.dialog() as dialog:

        with ui.card().classes('w-full max-w-xl'):

            ui.label(
                f'MANAGE {SECTIONS[section].upper()}'
            ).classes('text-xl font-bold')

            title = ui.input(
                'Title',
                value=item['title'] if item else ''
            ).classes('w-full')

            description = ui.textarea(
                'Description / Details',
                value=item['description'] if item else ''
            ).classes('w-full')

            year = ui.input(
                'Year / Period',
                value=item['year'] if item else ''
            ).classes('w-full')

            link = ui.input(
                'Link (optional)',
                value=item['link'] if item else ''
            ).classes('w-full')

            def submit():

                if not title.value.strip():
                    ui.notify('Title is required.', type='warning')
                    return

                save_item(
                    section,
                    title.value.strip(),
                    description.value,
                    year.value,
                    link.value,
                    item_id
                )

                dialog.close()

                ui.notify('Information saved.')
                ui.navigate.reload()

            with ui.row().classes('justify-end w-full'):

                ui.button(
                    'Cancel',
                    on_click=dialog.close
                ).props('flat')

                ui.button(
                    'Save',
                    on_click=submit
                ).props('color=primary')

    dialog.open()


# =========================================================
# 11. DELETE CONFIRMATION
# =========================================================

def confirm_delete_project(project):

    if not require_admin():
        return

    with ui.dialog() as dialog:

        with ui.card():

            ui.label(
                'Delete Project?'
            ).classes('text-xl font-bold')

            ui.label(project['title'])

            def execute():

                delete_project(project['id'])

                dialog.close()

                ui.notify('Project deleted.')
                ui.navigate.reload()

            with ui.row():

                ui.button(
                    'Cancel',
                    on_click=dialog.close
                ).props('flat')

                ui.button(
                    'Delete',
                    on_click=execute
                ).props('color=negative')

    dialog.open()


def confirm_delete_item(item, section):

    if not require_admin():
        return

    with ui.dialog() as dialog:

        with ui.card():

            ui.label('Delete this information?')

            def execute():

                delete_item(item['id'], section)

                dialog.close()

                ui.notify('Information deleted.')
                ui.navigate.reload()

            with ui.row():

                ui.button(
                    'Cancel',
                    on_click=dialog.close
                ).props('flat')

                ui.button(
                    'Delete',
                    on_click=execute
                ).props('color=negative')

    dialog.open()


# =========================================================
# 12. LOGIN PAGE
# =========================================================

def show_login():

    with ui.dialog() as dialog:

        with ui.card().classes(
            'w-full max-w-md p-6'
        ):

            ui.icon(
                'admin_panel_settings',
                size='3rem'
            ).classes('text-blue-600')

            ui.label(
                'ADMINISTRATOR LOGIN'
            ).classes('text-2xl font-bold')

            ui.label(
                'Only the portfolio owner can edit this website.'
            ).classes('text-gray-500')

            username = ui.input(
                'Username'
            ).classes('w-full')

            password = ui.input(
                'Password',
                password=True,
                password_toggle_button=True
            ).classes('w-full')

            def submit():

                login(
                    username.value or '',
                    password.value or ''
                )

            ui.button(
                'Login',
                icon='login',
                on_click=submit
            ).props('color=primary unelevated').classes('w-full')

    dialog.open()


# =========================================================
# 13. PUBLIC PROJECT DISPLAY
# =========================================================

def render_projects():

    projects = get_projects()

    if not projects:

        ui.label(
            'No projects have been published yet.'
        ).classes('text-gray-500')

        return

    with ui.grid(columns=3).classes('w-full gap-5'):

        for project in projects:

            with ui.card().classes(
                'w-full shadow-md'
            ):

                if project['cover']:

                    path = PROJECT_DIR / project['cover']

                    if path.exists():

                        ui.image(
                            f'/projects/{project["cover"]}'
                        ).classes(
                            'w-full h-48 object-cover rounded-lg'
                        )

                ui.label(
                    project['title']
                ).classes('text-xl font-bold')

                ui.label(
                    project['category']
                ).classes('text-sm text-blue-600')

                ui.badge(project['status'])

                ui.label(
                    project['description'] or ''
                ).classes('text-sm')

                if project['software']:

                    ui.label(
                        f'Software: {project["software"]}'
                    ).classes('text-xs text-gray-500')

                ui.button(
                    'View Details',
                    on_click=lambda p=project: show_project_details(p)
                ).props('flat color=primary')

                if is_admin():

                    with ui.row():

                        ui.button(
                            'Edit',
                            on_click=lambda p=project: open_project_form(p)
                        ).props('flat color=primary')

                        ui.button(
                            'Delete',
                            on_click=lambda p=project: confirm_delete_project(p)
                        ).props('flat color=negative')


def show_project_details(project):

    with ui.dialog() as dialog:

        with ui.card().classes('w-full max-w-2xl'):

            ui.label(
                project['title']
            ).classes('text-2xl font-bold')

            if project['cover']:

                image_path = PROJECT_DIR / project['cover']

                if image_path.exists():

                    ui.image(
                        f'/projects/{project["cover"]}'
                    ).classes('w-full rounded-lg')

            details = [
                ('Category', project['category']),
                ('Year', project['year']),
                ('Status', project['status']),
                ('Software', project['software']),
                ('Description', project['description']),
                ('Methodology', project['methodology']),
                ('Results', project['results']),
            ]

            for label, value in details:

                if value:

                    ui.label(label).classes('font-bold')
                    ui.label(value).classes('text-sm')

            if project['project_link']:

                ui.link(
                    'Open Project Link',
                    project['project_link'],
                    new_tab=True
                )

            ui.button(
                'Close',
                on_click=dialog.close
            ).props('color=primary')

    dialog.open()


# =========================================================
# 14. PUBLIC INFORMATION SECTIONS
# =========================================================

def render_information_section(section):

    items = get_items(section)

    with ui.column().classes('w-full gap-3'):

        for item in items:

            with ui.card().classes('w-full'):

                ui.label(
                    item['title']
                ).classes('text-lg font-bold')

                if item['year']:
                    ui.label(item['year']).classes(
                        'text-sm text-blue-600'
                    )

                if item['description']:
                    ui.label(item['description'])

                if item['link']:

                    ui.link(
                        'View More',
                        item['link'],
                        new_tab=True
                    )

                if is_admin():

                    with ui.row():

                        ui.button(
                            'Edit',
                            on_click=lambda i=item: open_item_form(section, i)
                        ).props('flat color=primary')

                        ui.button(
                            'Delete',
                            on_click=lambda i=item: confirm_delete_item(i, section)
                        ).props('flat color=negative')

        if is_admin():

            ui.button(
                f'Add {SECTIONS[section]}',
                icon='add',
                on_click=lambda: open_item_form(section)
            ).props('color=primary outline')


# =========================================================
# 15. ADMIN DASHBOARD
# =========================================================

def show_admin_dashboard():

    if not require_admin():
        return

    projects = get_projects()

    completed = sum(
        p['status'] == 'Completed' for p in projects
    )

    ongoing = sum(
        p['status'] == 'In Progress' for p in projects
    )

    with ui.card().classes('w-full'):

        ui.label(
            'ADMIN DASHBOARD'
        ).classes('text-2xl font-bold')

        ui.label(
            'Manage your personal engineering portfolio.'
        ).classes('text-gray-500')

        with ui.grid(columns=3).classes('w-full gap-3'):

            for label, value in [
                ('Total Projects', len(projects)),
                ('Completed', completed),
                ('In Progress', ongoing),
            ]:

                with ui.card():

                    ui.label(label).classes('text-gray-500')
                    ui.label(str(value)).classes(
                        'text-3xl font-bold'
                    )

        ui.separator()

        ui.button(
            'Personalization Studio',
            icon='palette',
            on_click=open_personalization
        ).props('color=primary').classes('w-full')

        ui.button(
            'Add New Project',
            icon='add',
            on_click=lambda: open_project_form()
        ).props('color=primary outline').classes('w-full')

        ui.button(
            'Edit Profile & Background',
            icon='image',
            on_click=open_personalization
        ).props('outline').classes('w-full')


# =========================================================
# 16. MAIN WEBSITE
# =========================================================

@ui.page('/')
def main_page():

    settings = get_settings()

    admin = is_admin()

    bg_color = settings['background_color']
    text_color = settings['text_color']
    accent = settings['accent_color']
    background_image = settings['background_image']

    background_css = f'background-color: {bg_color};'

    if background_image:

        background_css += (
            f"background-image: linear-gradient("
            f"rgba(0,0,0,0.48), rgba(0,0,0,0.48)), "
            f"url('/backgrounds/{background_image}');"
            f"background-size: cover;"
            f"background-position: center;"
            f"background-attachment: fixed;"
        )

    ui.colors(primary=accent)

    ui.add_head_html("""
        <style>
            body {
                margin: 0;
                font-family: Arial, sans-serif;
            }

            .hero {
                background-size: cover;
                background-position: center;
                border-radius: 18px;
                padding: 55px 35px;
                min-height: 220px;
                display: flex;
                flex-direction: column;
                justify-content: center;
            }

            .section-title {
                font-size: 25px;
                font-weight: 800;
                margin-bottom: 15px;
            }

            .nav-link {
                cursor: pointer;
            }
        </style>
    """)

    ui.query('body').style(background_css)

    # NAVIGATION

    with ui.header().classes(
        'items-center justify-between px-5'
    ).style(
        f'background-color: {bg_color}; color: {text_color};'
    ):

        ui.label(
            'HUSSEIN | ENGINEERING'
        ).classes('text-lg font-bold')

        with ui.row().classes('items-center'):

            if admin:

                ui.badge(
                    'ADMIN MODE',
                    color='positive'
                )

                ui.button(
                    'Personalize',
                    icon='palette',
                    on_click=open_personalization
                ).props('flat color=white')

                ui.button(
                    'Logout',
                    icon='logout',
                    on_click=logout
                ).props('flat color=white')

            else:

                ui.button(
                    'Admin Login',
                    icon='lock',
                    on_click=show_login
                ).props('flat color=white')

    # MAIN CONTENT

    with ui.column().classes(
        'w-full max-w-7xl mx-auto p-5 gap-8'
    ):

        # HERO SECTION

        with ui.element('div').classes('hero').style(
            f'background-color: {bg_color}; color: {text_color};'
            + (
                f"background-image: linear-gradient("
                f"rgba(0,0,0,0.48), rgba(0,0,0,0.48)), "
                f"url('/backgrounds/{background_image}');"
                if background_image else ''
            )
        ):

            if settings['profile_image']:

                profile_path = (
                    BACKGROUND_DIR / settings['profile_image']
                )

                if profile_path.exists():

                    ui.image(
                        f'/backgrounds/{settings["profile_image"]}'
                    ).classes(
                        'w-28 h-28 rounded-full object-cover'
                    )

            ui.label(
                settings['name']
            ).classes('text-4xl font-bold')

            ui.label(
                settings['headline']
            ).classes('text-lg')

            ui.label(
                settings['location']
            ).classes('text-sm')

        # ABOUT ME

        with ui.column().classes('w-full gap-2'):

            ui.label(
                'ABOUT ME'
            ).classes('section-title')

            ui.label(
                settings['about']
            ).classes('text-base leading-relaxed')

            if settings['email']:

                ui.label(
                    f'Email: {settings["email"]}'
                )

        # EDUCATION

        with ui.column().classes('w-full gap-2'):

            ui.label(
                'EDUCATION'
            ).classes('section-title')

            render_information_section('education')

        # EXPERIENCE

        with ui.column().classes('w-full gap-2'):

            ui.label(
                'EXPERIENCE'
            ).classes('section-title')

            render_information_section('experience')

        # PROJECTS

        with ui.column().classes('w-full gap-3'):

            ui.label(
                'ENGINEERING PROJECTS'
            ).classes('section-title')

            render_projects()

        # SKILLS

        with ui.column().classes('w-full gap-2'):

            ui.label(
                'TECHNICAL SKILLS'
            ).classes('section-title')

            render_information_section('skills')

        # CERTIFICATES

        with ui.column().classes('w-full gap-2'):

            ui.label(
                'CERTIFICATES'
            ).classes('section-title')

            render_information_section('certificates')

        # PUBLICATIONS

        with ui.column().classes('w-full gap-2'):

            ui.label(
                'RESEARCH & PUBLICATIONS'
            ).classes('section-title')

            render_information_section('publications')

        # ADMIN DASHBOARD

        if admin:

            ui.separator()

            show_admin_dashboard()

        # FOOTER

        ui.separator()

        with ui.column().classes(
            'w-full items-center py-5'
        ):

            ui.label(
                f'© 2026 {settings["name"]}'
            ).classes('font-bold')

            ui.label(
                'Chemical Engineering Portfolio'
            ).classes('text-sm text-gray-500')


# =========================================================
# 17. RUN APPLICATION
# =========================================================

ui.run(
    title='Hussein | Chemical Engineering Portfolio',
    favicon='⚗️',
    host='0.0.0.0',
    port=int(os.getenv('PORT', 8080)),
    reload=False,
    storage_secret=STORAGE_SECRET,
)