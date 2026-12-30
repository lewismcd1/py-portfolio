import asyncio
import logging
import os
import re
import smtplib
import ssl
import time
from collections import deque
from datetime import date
from email.message import EmailMessage

import certifi
import reflex as rx
from dotenv import load_dotenv
from reflex.style import resolved_color_mode, set_color_mode

load_dotenv()

logger = logging.getLogger(__name__)

# Contact form limits, enforced on the server as well as in the browser.
MAX_NAME = 100
MAX_EMAIL = 254
MIN_MESSAGE = 10
MAX_MESSAGE = 5000
SEND_COOLDOWN = 60  # seconds between messages from one browser session
MAX_SENDS_PER_HOUR = 20  # across all visitors, to protect the inbox

EMAIL_PATTERN = re.compile(r"[^@\s<>()\[\],;:\\\"]+@[^@\s<>()\[\],;:\\\"]+\.[A-Za-z0-9-]{2,}")

_recent_sends: deque = deque()


def claim_send_slot() -> bool:
    """Count a send towards the hourly limit; False if the limit is reached."""
    now = time.time()
    while _recent_sends and now - _recent_sends[0] > 3600:
        _recent_sends.popleft()
    if len(_recent_sends) >= MAX_SENDS_PER_HOUR:
        return False
    _recent_sends.append(now)
    return True


def send_contact_email(name: str, email: str, message: str) -> None:
    """Send a contact form message using Gmail SMTP. Raises if it can't be sent."""
    sender = os.environ["GMAIL_ADDRESS"]
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = os.environ["RECEIVER_EMAIL"]
    msg["Reply-To"] = email
    msg["Subject"] = f"New Contact Form Submission from {name}"
    # Plain text, so visitors can't put links or markup into the email.
    msg.set_content(f"Name: {name}\nEmail: {email}\n\n{message}\n")

    with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as server:
        # The default context checks Gmail's certificate before the password is sent.
        server.starttls(context=ssl.create_default_context(cafile=certifi.where()))
        server.login(sender, os.environ["GMAIL_APP_PASSWORD"])
        server.send_message(msg)


class State(rx.State):
    status: str = ""
    sent: bool = False
    sending: bool = False
    _last_sent: float = 0.0

    @rx.event
    def on_mount(self):
        self.status = ""
        self.sent = False
        self.sending = False

    @rx.event
    async def handle_submit(self, form_data: dict):
        """Validate the contact form and send it."""
        # Collapse whitespace so a name can't add extra email headers.
        name = " ".join(str(form_data.get("name", "")).split())
        email = str(form_data.get("email", "")).strip()
        message = str(form_data.get("message", "")).strip()

        # Hidden field: people never see it, but bots tend to fill it in.
        if form_data.get("website"):
            self.sent = True
            return

        if not name or not email or not message:
            self.status = "All fields are required!"
            return
        if len(name) > MAX_NAME or len(email) > MAX_EMAIL or len(message) > MAX_MESSAGE:
            self.status = "Your message is too long! Please shorten it."
            return
        if not EMAIL_PATTERN.fullmatch(email):
            self.status = "Please enter a valid email address!"
            return
        if len(message) < MIN_MESSAGE:
            self.status = "Your message is too short! Please provide more details."
            return
        if time.time() - self._last_sent < SEND_COOLDOWN:
            self.status = "Please wait a minute before sending another message."
            return
        if not all(os.getenv(k) for k in ("GMAIL_ADDRESS", "GMAIL_APP_PASSWORD", "RECEIVER_EMAIL")):
            logger.error("Contact form: email settings are missing")
            self.status = "Sorry, the contact form is unavailable. Please reach me on LinkedIn."
            return
        if not claim_send_slot():
            self.status = "Too many messages right now. Please try again later."
            return

        self.status = ""
        self.sending = True
        yield
        try:
            # In a thread, so a slow mail server doesn't freeze the site for others.
            await asyncio.to_thread(send_contact_email, name, email, message)
            self._last_sent = time.time()
            self.sent = True
        except Exception:
            # Details go to the server log, not to the visitor.
            logger.exception("Contact form: sending failed")
            self.status = "Sorry, your message couldn't be sent. Please try again later."
        finally:
            self.sending = False


# Terminal green, darkened in light mode so it is readable on white
GREEN = rx.color_mode_cond(light="#15803d", dark="rgba(0, 255, 0, 0.8)")

hover_animation: dict = {
    "transition": "transform 0.3s ease",
    "_hover": {
        "transform": "scale(1.05)",
    },
}

dots: dict = {
   "@keyframes dots": {
       "0%": {"background_position":"0 0"},
       "100%": {"background_position": "40px 40px"},
   },
   "animation": "dots 4s linear infinite alternate-reverse both",
    "background": "radial-gradient(circle, rgba(128,128,128,0.3) 1px, transparent 1px)",
    "background_size": "25px 25px",
}

wave: dict = {
   "@keyframes wave": {
       "0%": {"transform":"rotate(45deg)"},
       "100%": {"transform":"rotate(-15deg)"},
   },
   "animation": "wave 0.8s cubic-bezier(0.25, 0.46, 0.45, 0.94) infinite alternate-reverse both",
}
cursor_blink: dict = {
    "@keyframes blink": {
        "0%": {"opacity": "0"},
        "50%": {"opacity": "1"},
        "100%": {"opacity": "0"},
    },
    "animation": "blink 1s step-end infinite",
}

css: dict = {
    "app": {
        "dark": {"bg": "#15171b", "color": "white"},
        "light": {"bg": "white", "color": "black"},
    },
    "header":{
        "width": "100%",
        "height": "50px",
        "padding":[
            "0rem 1rem", 
            "0rem 1rem", 
            "0rem 1rem", 
            "0rem 8rem", 
            "0rem 8rem",
            ],
        "transition": "all 550ms ease",
    },
    "main":{
        "property": {
            "width":"100%",
            "align_items": "center",
        }
    },
    "footer":{
        "width":"100%",
        "height": "50px",
        "align_items": "center",
        "justify_content": "center",
    }
}

# Brand icons (removed from Reflex's built-in Lucide icon set)
def brand_icon(name: str) -> rx.Component:
    shapes = {
        "github": [
            rx.el.path(d="M15 22v-4a4.8 4.8 0 0 0-1-3.5c3 0 6-2 6-5.5.08-1.25-.27-2.48-1-3.5.28-1.15.28-2.35 0-3.5 0 0-1 0-3 1.5-2.64-.5-5.36-.5-8 0C6 2 5 2 5 2c-.3 1.15-.3 2.35 0 3.5A5.403 5.403 0 0 0 4 9c0 3.5 3 5.5 6 5.5-.39.49-.68 1.05-.85 1.65-.17.6-.22 1.23-.15 1.85v4"),
            rx.el.path(d="M9 18c-4.51 2-5-2-7-2"),
        ],
        "linkedin": [
            rx.el.path(d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-2-2 2 2 0 0 0-2 2v7h-4v-7a6 6 0 0 1 6-6z"),
            rx.el.path(d="M2 9h4v12H2z"),
            rx.el.path(d="M4 2a2 2 0 1 0 0 4a2 2 0 1 0 0-4z"),
        ],
    }
    return rx.el.svg(
        *shapes[name],
        view_box="0 0 24 24",
        width="24px",
        height="24px",
        style={
            "fill": "none",
            "stroke": "currentColor",
            "stroke_width": "2",
            "stroke_linecap": "round",
            "stroke_linejoin": "round",
        },
    )

# Dark Mode Toggle Component
def dark_mode_toggle() -> rx.Component:
    return rx.segmented_control.root(
        rx.segmented_control.item(
            rx.icon(tag="sun", size=15, custom_attrs={"aria-label": "Light mode"}),
            value="light",
        ),
        rx.segmented_control.item(
            rx.icon(tag="moon", size=15, custom_attrs={"aria-label": "Dark mode"}),
            value="dark",
        ),
        on_change=set_color_mode,
        variant="classic",
        radius="large",
        spacing="2",
        value=resolved_color_mode,
    )

def scroll_to_top_component() -> rx.Component:
    return rx.box(
        rx.button(
            "↑", 
            on_click=rx.call_script("window.scrollTo({top: 0, behavior: 'smooth'})"),
            custom_attrs={"aria-label": "Scroll to top"},
            position="fixed",
            bottom="4rem",  # clears the "Built with Reflex" badge
            right="2rem",
            padding="0.5rem",
            font_size="1.5rem",
            border_radius="50%", 
            background="rgba(0, 0, 0, 0.6)",
            color="white",  
            box_shadow="0 2px 10px rgba(0, 0, 0, 0.2)",
            transition="background 0.3s ease",
            _hover={"background": "rgba(0, 0, 0, 0.8)"},
            _active={"background": "rgba(0, 0, 0, 0.9)"},
        )
    )

# Sections of the page, in order: (element id, side nav label)
SECTIONS = [
    ("home", "home"),
    ("whoami", "whoami"),
    ("lead", "lead"),
    ("certs", "certs"),
    ("projects", "projects"),
    ("contact", "contact"),
]


def page_section(section_id: str, *children) -> rx.Component:
    """A section that fills the screen. Styled in assets/styles.css."""
    return rx.el.section(
        rx.vstack(*children, spacing="6", align_items="center", width="100%"),
        id=section_id,
        class_name="page-section",
    )


def side_nav() -> rx.Component:
    """Fixed side nav. assets/nav.js highlights the section on screen."""
    return rx.el.nav(
        *[
            rx.el.a(
                rx.el.span(class_name="side-nav-dot", custom_attrs={"aria-hidden": "true"}),
                rx.el.span(label, class_name="side-nav-label"),
                href=f"#{section_id}",
            )
            for section_id, label in SECTIONS
        ],
        class_name="side-nav",
        custom_attrs={"aria-label": "Page sections"},
    )


# header class
class Header:
    def __init__(self) -> None:
        self.header: rx.Hstack = rx.hstack(style=css.get("header"), position="sticky", top="0", z_index="1000", margin_top="0.5rem")
        self.theme: rx.Component = rx.box(dark_mode_toggle())

    def compile_component(self):
        return[rx.spacer(), self.theme]
    
    def build(self):
         self.header.children = self.compile_component()
         return self.header

# main content area
class Main:
    def __init__(self) -> None:
        self.box: rx.Box = rx.box(width="100%")

        # Header Section
        self.name: rx.Hstack = rx.hstack(
            rx.heading(
                "Hi, I'm Lewis",
                font_size=["2rem", "2.85rem", "4rem", "5rem", "5rem"],
                font_weight="900",
                style={
                    "background": "linear-gradient(to right, rgba(169, 169, 169, 0.8), rgba(105, 105, 105, 0.8))",
                    "background_clip": "text",
                    "-webkit-background-clip": "text",
                    "-moz-background-clip": "text",  
                    "color": "transparent",
                    "display": "inline-block",  
                    "white_space": "nowrap", 
                    "line_height": "1.2", 
                    "padding": "0.2em 0", 
                    "vertical_align": "middle",
                },
            ),
            rx.heading(
                "👋🏻",
                as_="span",
                custom_attrs={"aria-hidden": "true"},
                font_size="2rem",
                font_weight="900",
                vertical_align="middle",
                style=wave,
            ),
            spacing="2",
            align_items="center",  # Ensure both headings are aligned vertically
        )

        # Badges Section
        titles = ["Lead Security Engineer", "Cloud Security", "Security Automation"]
        self.badges = rx.hstack(*[self.create_badge(title) for title in titles], spacing="2", wrap="wrap", justify="center")

        # Sections
        self.crumbs = self.create_custom_breadcrumb()
        self.whoami = self.create_whoami_section()
        self.skills_section = self.create_skills_section()
        self.leadership_section = self.create_leadership_section()
        self.contact: rx.Component = self.create_contact_form()
        self.certifications_section = self.create_certifications_section()
        self.projects_section = self.create_projects_section()

        self.scroll_to_top_button = scroll_to_top_component()
    
    def create_badge(self, title: str) -> rx.Component:
        return rx.badge(
            title,
            variant="solid",
            padding=["0.15rem 0.35rem", "0.15rem 0.35rem", "0.15rem 1rem", "0.15rem 1rem", "0.15rem 1rem"],
        )

    def create_skills_section(self) -> rx.Component:
        skills = [
            {"name": "Python", "icon": "🐍"},
            {"name": "PowerShell", "icon": "💻"},
            {"name": "AWS/Azure", "icon": "☁️"},
            {"name": "CloudFormation", "icon": "🛠️"},
        ]
        skill_items = [
            rx.vstack(
                rx.text(skill["icon"], font_size="36px"),
                rx.text(skill["name"], font_size="14px", text_align="center"),
                spacing="2",
                align_items="center"
            )
            for skill in skills
        ]
        return rx.hstack(*skill_items, spacing="4", justify_content="center", align_items="center", wrap="wrap")

    def create_leadership_section(self) -> rx.Component:
        areas = [
            {
                "title": "Vulnerability Management",
                "description": "Made major improvements to how vulnerabilities are managed across the programme.",
                "icon": "bug",
            },
            {
                "title": "Application Security",
                "description": "Introduced static and dynamic application security testing (SAST and DAST).",
                "icon": "code",
            },
            {
                "title": "Security Operations",
                "description": "Improved SecOps processes and automated more of the work.",
                "icon": "workflow",
            },
            {
                "title": "Threat Intelligence",
                "description": "Strengthened the programme's threat intelligence capability.",
                "icon": "radar",
            },
            {
                "title": "Cloud Security",
                "description": "Designing, building and automating security controls in AWS and Azure.",
                "icon": "cloud",
            },
        ]
        area_cards = [
            rx.vstack(
                rx.hstack(
                    rx.icon(tag=area["icon"], size=22, color=GREEN, flex_shrink="0"),
                    rx.heading(area["title"], as_="h3", size="4"),
                    spacing="2",
                    align_items="center",
                ),
                rx.text(area["description"], size="3"),
                spacing="2",
                width="300px",
                max_width="100%",
                padding="1rem",
                background=rx.color("gray", 2),
                border=f"1px solid {rx.color('gray', 5)}",
                border_radius="10px",
            )
            for area in areas
        ]
        return rx.vstack(
            rx.heading(
                "What I Lead",
                as_="h2",
                font_size="2rem",
                font_weight="600",
                font_family="monospace",
                color=GREEN,
                text_align="center",
            ),
            rx.text(
                "I set the roadmap, tooling, standards and reporting for the security engineering "
                "programme, and I manage one engineer.",
                line_height="1.5",
                text_align="center",
                max_width="640px",
            ),
            rx.hstack(
                *area_cards,
                spacing="5",
                justify_content="center",
                align_items="stretch",
                wrap="wrap",
            ),
            spacing="5",
            align_items="center",
            width="100%",
        )

    def create_contact_form(self) -> rx.Component:
        def field(label: str, control: rx.Component) -> rx.Component:
            return rx.el.label(rx.text(label, size="2", margin_bottom="0.25rem"), control, width="100%")

        form = rx.form(
            rx.vstack(
                field("Name", rx.input(name="name", required=True, max_length=MAX_NAME, auto_complete="name", width="100%")),
                field("Email", rx.input(name="email", type="email", required=True, max_length=MAX_EMAIL, auto_complete="email", width="100%")),
                field("Message", rx.text_area(name="message", required=True, max_length=MAX_MESSAGE, rows="5", width="100%")),
                # Spam trap, hidden from people and screen readers
                rx.el.div(
                    rx.el.input(name="website", tab_index=-1, auto_complete="off"),
                    custom_attrs={"aria-hidden": "true"},
                    style={"display": "none"},
                ),
                rx.button("Send", type="submit", loading=State.sending, color_scheme="blue", width="100%"),
                rx.text(State.status, color_scheme="red", role="alert", min_height="1.5rem"),
                spacing="3",
                width="100%",
            ),
            on_submit=State.handle_submit,
            width="100%",
        )
        return rx.vstack(
            rx.heading(
                "Contact",
                as_="h2",
                font_size=["1.5rem", "2rem", "2rem"],
                font_weight="600",
                font_family="monospace",
                color=GREEN,
            ),
            rx.cond(
                State.sent,
                rx.text("Thanks! Your message has been sent.", color_scheme="green", role="status"),
                form,
            ),
            align_items="center",
            width="100%",
            max_width="480px",
        )

    def create_whoami_section(self) -> rx.Component:
        return rx.vstack(
            rx.box(
                rx.hstack(
                    rx.heading(
                        "whoami",
                        as_="h2",
                        font_size="2rem",
                        font_weight="700",
                        font_family="monospace",
                        color="rgba(0, 255, 0, 0.8)",
                    ),
                    rx.text(
                        "_",
                        font_size="2rem",
                        font_weight="700",
                        font_family="monospace",
                        color="rgba(0, 255, 0, 0.8)",
                        style={**cursor_blink, "position": "relative", "top": "-11px"},  # Adjust position
                    ),
                    spacing="1",
                ),
                background="black",
                padding="1rem",
                border_radius="5px",
                box_shadow="0 0 10px rgba(0, 255, 0, 0.3)",
                style={"animation": "fadeIn 2s ease-out"},
                height="4rem",
            ),
            rx.text(
                "I'm a Lead Security Engineer and I own the security engineering programme, "
                "from setting its direction to seeing the work delivered. My background is hands-on "
                "security: designing, building and automating the controls that protect "
                "systems, applications and data.",
                font_size="1rem",
                line_height="1.5",
                spacing="3",
                text_align="center",
                width=["100%", "90%", "80%"],
                max_width="800px",
            ),
            spacing="6",
            align_items="center",
            justify_content="center",
            padding="6",
        )

    def create_custom_breadcrumb(self) -> rx.Component:
        data = [
            ["github", "GitHub", "https://github.com/lewismcd1"],
            ["linkedin", "LinkedIn", "https://www.linkedin.com/in/lewis-mcdonald-6083b3153"],
        ]
        breadcrumb_items = []

        for i, (icon_name, title, url) in enumerate(data):
            breadcrumb_items.append(
                rx.link(
                    rx.vstack(
                        brand_icon(icon_name),
                        rx.text(title, font_size="12px", text_align="center"),
                        spacing="2",
                        align_items="center"
                    ),
                    href=url,
                    is_external=True,
                    style={"textDecoration": "none"},
                )
            )
            if i < len(data) - 1:
                breadcrumb_items.append(rx.text("", margin="0 8px"))

        return rx.hstack(
            *breadcrumb_items,
            align_items="center",
            justify_content="start",
            spacing="2",
        )
    
    def create_certifications_section(self) -> rx.Component:
        return rx.box(
            rx.heading(
                "Certifications",
                as_="h2",
                font_size="2rem",
                font_weight="600",
                font_family="monospace",
                color=GREEN,
                margin_bottom="0.5rem",
                text_align="center",
            ),
            rx.vstack(
                rx.hstack(
                    rx.icon(tag="shield", box_size="24px", color=GREEN),
                    rx.text("AWS Certified Security – Specialty (valid until 2028)"),
                    spacing="2",
                    align_items="center",
                ),
                rx.hstack(
                    rx.icon(tag="cloud", box_size="24px", color=GREEN),
                    rx.text("AWS SysOps Administrator Associate (previously held)"),
                    spacing="2",
                    align_items="center",
                ),
                rx.hstack(
                    rx.icon(tag="award", box_size="24px", color=GREEN),
                    rx.text("CCNA Routing & Switching (previously held)"),
                    spacing="2",
                    align_items="center",
                ),
                align_items="center",
                justify_content="center",
                spacing="2",
                margin_top="2rem",
            ),
        )

    def create_projects_section(self) -> rx.Component:
        projects = [
            {
                "title": "AWS Security Architecture",
                "description": "Implemented a multi-layer security architecture for a large-scale AWS deployment.",
                "icon": "shield-check",
            },
            {
                "title": "Automated Firewall Policy Checks",
                "description": "Developed automated security compliance checks using ServiceNow API, Lambda and various other AWS services.",
                "icon": "clipboard-check",
            },
            {
                "title": "CyberArk PAM Implementation",
                "description": "Designed and deployed a secure CyberArk PAM environment. This was fully automated within AWS.",
                "icon": "key-round",
            },
        ]

        project_cards = [
            rx.box(
                rx.center(
                    rx.icon(tag=project["icon"], size=48, color=GREEN),
                    height="120px",
                    background=rx.color("gray", 3),
                ),
                rx.box(
                    rx.heading(project["title"], as_="h3", size="5", margin_bottom="0.5rem"),
                    rx.text(project["description"]),
                    padding="1rem",
                ),
                width="300px",
                max_width="100%",
                background=rx.color("gray", 2),
                border=f"1px solid {rx.color('gray', 5)}",
                style=hover_animation,
                box_shadow="0 4px 8px rgba(0, 0, 0, 0.2)",
                border_radius="10px",
                overflow="hidden",
            )
            for project in projects
        ]

        return rx.box(
            rx.heading(
                "Projects",
                as_="h2",
                font_size="2rem",
                font_weight="600",
                font_family="monospace",
                color=GREEN,
                margin_bottom="1.5rem",
                text_align="center",
            ),
            rx.hstack(
                *project_cards,
                spacing="5",
                justify_content="center",
                align_items="stretch",
                wrap="wrap",
            ),
            spacing="6",
            align_items="center",
            justify_content="center",
            padding="6",
        )

    def compile_component(self):
        return rx.vstack(
            page_section("home", self.name, self.badges, self.crumbs),
            page_section("whoami", self.whoami, self.skills_section),
            page_section("lead", self.leadership_section),
            page_section("certs", self.certifications_section),
            page_section("projects", self.projects_section),
            page_section("contact", self.contact),
            self.scroll_to_top_button,
            style=css.get("main").get("property"),
            spacing="0",
        )

    def build(self):
        self.box.children = [self.compile_component()]
        return self.box

# footer class
class Footer:
    def __init__(self) -> None:
        self.footer: rx.Hstack = rx.hstack(
            id="footer",
            style={**css.get("footer")},
        )
        self.footer.children.append(
            rx.text(
                f"Copyright {date.today().year} Lewis McDonald",
                font_size="10px",
                font_weight="semibold",
            )
        )
    
    def build(self):
        return self.footer


@rx.page(
    route="/",
    on_load=State.on_mount,
    title="Lewis McDonald | Lead Security Engineer",
    description="Lewis McDonald is a Lead Security Engineer who owns a security engineering programme, with a background in AWS and Azure cloud security and automation.",
)
def landing() -> rx.Component:
    header: object = Header().build()
    main: object = Main().build()
    footer: object = Footer().build()
    return rx.vstack(
        # Components
        side_nav(),
        header,
        main,
        footer,
        rx.script(src="/nav.js"),
        spacing="0",
        style=dots,
    )

app = rx.App(style=css.get("app"), stylesheets=["/styles.css"], html_lang="en")
