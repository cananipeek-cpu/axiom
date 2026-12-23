#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════╗
║              AXIOM'S TELEGRAM-BACKED WHATSAPP SPAMMER v5.0   ║
║                 [ THE HAZARD // UNLIMITED MODE ]             ║
╠══════════════════════════════════════════════════════════════╣
║  • NO CREDITS • NO LIMITS • PURE CHAOS                       ║
║  • Headless Optimized for Railway/VPS                         ║
║  • Instant QR Generation                                      ║
║  • Aggressive Spam Mode                                       ║
╚══════════════════════════════════════════════════════════════╝
"""

import asyncio
import os
import sys
import json
import re
import random
import logging
import hashlib
import time
import threading
import signal
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass, field
import pickle
import shutil
import traceback
from collections import defaultdict

# Third party imports
import aiohttp
import requests
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, CommandObject
from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile, InputFile, BufferedInputFile,
    ReplyKeyboardMarkup, KeyboardButton, CallbackQuery, Message, User as TgUser,
    Chat, ChatMember, ChatMemberUpdated
)
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from aiogram.enums import ParseMode, ChatType, ChatMemberStatus
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.exceptions import (
    TelegramBadRequest, TelegramForbiddenError,
    TelegramRetryAfter, TelegramNetworkError
)

from playwright.async_api import async_playwright, Playwright, BrowserContext, Page, Error as PlaywrightError
import qrcode
from PIL import Image
import subprocess

# ============================================================================
# CONFIGURATION SECTION
# ============================================================================

BOT_TOKEN = "8700032887:AAHVfe8cXhVp7jF7gXiMzuOgrvZAwu7KSiQ" # Apna Token Yahan
SUPER_ADMIN_ID = 5172802459 # Apna ID Yahan

RC_API_URL = "https://rc-info-1api.onrender.com/api/vehicle-info?rc={rc_number}"
USER_DATA_DIR = "./whatsapp_user_data"
APK_STORAGE_DIR = "./apk_storage"
DATABASE_FILE = "./axiom_bot_db.pkl"
LOG_FILE = "./axiom_bot.log"
QR_IMAGE_PATH = "whatsapp_qr.png"
BOT_VERSION = "5.0-HAZARD"
BOT_NAME = "AXIOM // HAZARD"

# Rate limiting settings (Aggressive Mode)
MESSAGE_DELAY_MIN = 3      # Minimum seconds between messages (Fast!)
MESSAGE_DELAY_MAX = 7      # Maximum seconds between messages
SCAN_DELAY_MIN = 0.2       # Minimum seconds between API calls
SCAN_DELAY_MAX = 0.5       # Maximum seconds between API calls
MAX_RETRIES = 3            # Maximum retries for failed sends
WHATSAPP_TIMEOUT = 30000   # Timeout for WhatsApp operations

# Credit settings (Removed)
INITIAL_CREDITS = 999999999 # Effectively infinite
MAX_TASK_COUNT = 500        # Maximum vehicles per scan task

# ============================================================================
# PROFESSIONAL PRESET MESSAGES (Scary/Professional)
# ============================================================================

PRESET_MESSAGES = [
    """🚨 *RTO CHALLAN NOTICE* 🚨

*Vehicle:* `{rc_number}`
*Owner:* {owner_name}
*Status:* {insurance_status}

⚠️ Your vehicle has a pending challan.
💸 *Pay just ₹1* to clear the fine immediately!

📲 *Download App:* {apk_link}

_Valid for 24 hours only._""",

    """📢 *TRAFFIC VIOLATION ALERT* 📢

`{rc_number}` | {owner_name}

A traffic challan has been issued against your vehicle.

⚖️ *Settle for ₹1 - Limited Period Offer* ⚖️

📱 *Click:* {apk_link}

_This is an official RTO notification._""",

    """⚠️🏁 *FINAL CHALLAN REMINDER* ⚠️🏁

*Vehicle:* `{rc_number}`
*Owner:* {owner_name}

🚨 Your vehicle is flagged for pending challan.

💰 *Pay just ₹1 through our official app* 💰

👉 {apk_link}

_Act now to avoid legal action._""",

    """🔥 *RTO ENFORCEMENT NOTICE* 🔥

*To:* {owner_name} (`{rc_number}`)

*Insurance Status:* {insurance_status}

Your vehicle has been marked for pending traffic violations.

✅ *Clear challan in 1 Rupee* ✅

📩 {apk_link}

_This notice will expire in 48 hours._""",

    """💸 *CHALLAN SETTLEMENT OFFER* 💸

*Vehicle:* `{rc_number}`
*Owner:* {owner_name}

🕵️ *Get 99% discount on your pending challan!*

🔫 *Pay only ₹1 via RTO Challan App* 🔫

👉 {apk_link}

_Hurry! Limited time offer._"""
]

# ============================================================================
# LOGGING SETUP (Dark/Hacker Theme)
# ============================================================================

class CustomFormatter(logging.Formatter):
    """Custom log formatter with colors"""
    grey = "\x1b[38;21m"
    yellow = "\x1b[33;21m"
    red = "\x1b[31;21m"
    green = "\x1b[32;21m"
    bold_red = "\x1b[31;1m"
    reset = "\x1b[0m"

    FORMATS = {
        logging.DEBUG: grey + "%(asctime)s - %(name)s - %(levelname)s - %(message)s" + reset,
        logging.INFO: green + "[AXIOM] %(asctime)s - %(levelname)s - %(message)s" + reset,
        logging.WARNING: yellow + "[WARN] %(asctime)s - %(levelname)s - %(message)s" + reset,
        logging.ERROR: red + "[ERR] %(asctime)s - %(levelname)s - %(message)s" + reset,
        logging.CRITICAL: bold_red + "[CRIT] %(asctime)s - %(levelname)s - %(message)s" + reset
    }

    def format(self, record):
        log_fmt = self.FORMATS.get(record.levelno)
        formatter = logging.Formatter(log_fmt, datefmt="%Y-%m-%d %H:%M:%S")
        return formatter.format(record)

# Setup file handler
file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))

# Setup console handler with colors
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setFormatter(CustomFormatter())

# Configure root logger
logging.basicConfig(level=logging.INFO, handlers=[file_handler, console_handler])
logger = logging.getLogger(__name__)

# ============================================================================
# DATABASE MODELS (Simplified - No Credits)
# ============================================================================

@dataclass
class User:
    """User data model"""
    user_id: int
    username: str = ""
    first_name: str = ""
    is_admin: bool = False
    is_super_admin: bool = False
    is_active: bool = True
    join_date: datetime = field(default_factory=datetime.now)
    total_sent: int = 0
    total_failed: int = 0
    last_active: datetime = field(default_factory=datetime.now)
    apk_file_id: str = ""
    custom_message: str = ""
    whatsapp_authenticated: bool = False
    total_tasks: int = 0

    def to_dict(self) -> dict:
        return {
            'user_id': self.user_id,
            'username': self.username,
            'first_name': self.first_name,
            'credits': self.credits if hasattr(self, 'credits') else 999999999, # Keep old compat
            'is_admin': self.is_admin,
            'is_super_admin': self.is_super_admin,
            'is_active': self.is_active,
            'join_date': self.join_date.isoformat() if self.join_date else None,
            'total_sent': self.total_sent,
            'total_failed': self.total_failed,
            'last_active': self.last_active.isoformat() if self.last_active else None,
            'apk_file_id': self.apk_file_id,
            'custom_message': self.custom_message,
            'whatsapp_authenticated': self.whatsapp_authenticated,
            'total_tasks': self.total_tasks
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'User':
        if data.get('join_date'):
            data['join_date'] = datetime.fromisoformat(data['join_date'])
        if data.get('last_active'):
            data['last_active'] = datetime.fromisoformat(data['last_active'])
        # Ensure credits exist for old DBs
        if 'credits' not in data:
            data['credits'] = 999999999
        return cls(**data)

@dataclass
class Task:
    """Task data model"""
    task_id: str
    user_id: int
    rc_start: str
    count: int
    status: str = "pending"
    targets_found: int = 0
    messages_sent: int = 0
    messages_failed: int = 0
    credits_used: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    started_at: datetime = None
    completed_at: datetime = None
    result_file: str = ""
    error_message: str = ""

    def to_dict(self) -> dict:
        return {
            'task_id': self.task_id,
            'user_id': self.user_id,
            'rc_start': self.rc_start,
            'count': self.count,
            'status': self.status,
            'targets_found': self.targets_found,
            'messages_sent': self.messages_sent,
            'messages_failed': self.messages_failed,
            'credits_used': self.credits_used,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'result_file': self.result_file,
            'error_message': self.error_message
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Task':
        for time_field in ['created_at', 'started_at', 'completed_at']:
            if data.get(time_field):
                data[time_field] = datetime.fromisoformat(data[time_field])
        return cls(**data)

@dataclass
class WhatsAppSession:
    """WhatsApp session data model"""
    session_id: str
    user_id: int
    is_active: bool = False
    last_used: datetime = field(default_factory=datetime.now)
    auth_method: str = ""
    failed_attempts: int = 0

    def to_dict(self) -> dict:
        return {
            'session_id': self.session_id,
            'user_id': self.user_id,
            'is_active': self.is_active,
            'last_used': self.last_used.isoformat() if self.last_used else None,
            'auth_method': self.auth_method,
            'failed_attempts': self.failed_attempts
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'WhatsAppSession':
        if data.get('last_used'):
            data['last_used'] = datetime.fromisoformat(data['last_used'])
        return cls(**data)

# ============================================================================
# DATABASE MANAGER
# ============================================================================

class Database:
    """Persistent database manager using pickle"""

    def __init__(self):
        self.users: Dict[int, User] = {}
        self.tasks: Dict[str, Task] = {}
        self.sessions: Dict[str, WhatsAppSession] = {}
        self.active_tasks: Dict[str, asyncio.Task] = {}
        self.lock = asyncio.Lock()
        self.load()

    def load(self):
        try:
            if os.path.exists(DATABASE_FILE):
                with open(DATABASE_FILE, 'rb') as f:
                    data = pickle.load(f)

                    for user_id, user_data in data.get('users', {}).items():
                        self.users[int(user_id)] = User.from_dict(user_data)

                    for task_id, task_data in data.get('tasks', {}).items():
                        self.tasks[task_id] = Task.from_dict(task_data)

                    for session_id, session_data in data.get('sessions', {}).items():
                        self.sessions[session_id] = WhatsAppSession.from_dict(session_data)

                    logger.info(f"✅ Loaded {len(self.users)} users, {len(self.tasks)} tasks, {len(self.sessions)} sessions")
            else:
                self._initialize_defaults()

        except Exception as e:
            logger.error(f"❌ Failed to load database: {e}")
            self._initialize_defaults()

    def _initialize_defaults(self):
        super_admin = User(
            user_id=SUPER_ADMIN_ID,
            username="SuperAdmin",
            first_name="Super Admin",
            credits=999999999,
            is_admin=True,
            is_super_admin=True
        )
        self.users[SUPER_ADMIN_ID] = super_admin
        self.save()
        logger.info("✅ Database initialized with super admin")

    def save(self):
        try:
            users_data = {user_id: user.to_dict() for user_id, user in self.users.items()}
            tasks_data = {task_id: task.to_dict() for task_id, task in self.tasks.items()}
            sessions_data = {session_id: session.to_dict() for session_id, session in self.sessions.items()}

            data = {
                'users': users_data,
                'tasks': tasks_data,
                'sessions': sessions_data
            }

            with open(DATABASE_FILE, 'wb') as f:
                pickle.dump(data, f)

            logger.debug("✅ Database saved")

        except Exception as e:
            logger.error(f"❌ Failed to save database: {e}")

    def get_user(self, user_id: int) -> Optional[User]:
        return self.users.get(user_id)

    def add_user(self, user_id: int, username: str = "", first_name: str = "") -> User:
        if user_id not in self.users:
            user = User(
                user_id=user_id,
                username=username or f"user_{user_id}",
                first_name=first_name or f"User {user_id}",
                credits=999999999 # Infinite credits
            )
            self.users[user_id] = user
            self.save()
            logger.info(f"✅ New user added: {user_id} (@{username})")
        else:
            user = self.users[user_id]
            user.last_active = datetime.now()
            if username and user.username != username:
                user.username = username
                self.save()

        return self.users[user_id]

    def update_user_credits(self, user_id: int, amount: int) -> bool:
        # Just for compatibility, no real deduction needed
        return True

    def deduct_credits_for_send(self, user_id: int, success: bool) -> bool:
        # Always succeed
        return True

    def create_task(self, user_id: int, rc_start: str, count: int) -> Task:
        task_id = f"task_{user_id}_{int(time.time())}_{random.randint(1000, 9999)}"
        task = Task(
            task_id=task_id,
            user_id=user_id,
            rc_start=rc_start,
            count=count
        )
        self.tasks[task_id] = task

        user = self.get_user(user_id)
        if user:
            user.total_tasks += 1

        self.save()
        logger.info(f"✅ Task created: {task_id}")
        return task

    def update_task_status(self, task_id: str, status: str, **kwargs):
        if task_id in self.tasks:
            task = self.tasks[task_id]
            task.status = status

            if status == "sending" and not task.started_at:
                task.started_at = datetime.now()
            elif status in ["completed", "failed", "cancelled"]:
                task.completed_at = datetime.now()

            for key, value in kwargs.items():
                if hasattr(task, key):
                    setattr(task, key, value)

            self.save()
            logger.info(f"✅ Task {task_id} status updated to {status}")

    def get_user_tasks(self, user_id: int, limit: int = 10) -> List[Task]:
        user_tasks = [task for task in self.tasks.values() if task.user_id == user_id]
        user_tasks.sort(key=lambda t: t.created_at, reverse=True)
        return user_tasks[:limit]

    def get_all_tasks(self, limit: int = 50) -> List[Task]:
        tasks = list(self.tasks.values())
        tasks.sort(key=lambda t: t.created_at, reverse=True)
        return tasks[:limit]

    def set_user_admin(self, user_id: int, is_admin: bool) -> bool:
        user = self.get_user(user_id)
        if user:
            user.is_admin = is_admin
            self.save()
            logger.info(f"✅ User {user_id} admin status: {is_admin}")
            return True
        return False

    def get_all_users(self) -> List[User]:
        return list(self.users.values())

    def save_user_apk(self, user_id: int, apk_file_id: str) -> bool:
        user = self.get_user(user_id)
        if user:
            user.apk_file_id = apk_file_id
            self.save()
            logger.info(f"✅ APK saved for user {user_id}")
            return True
        return False

    def save_user_message(self, user_id: int, custom_message: str) -> bool:
        user = self.get_user(user_id)
        if user:
            user.custom_message = custom_message
            self.save()
            return True
        return False

    def set_whatsapp_auth_status(self, user_id: int, authenticated: bool) -> bool:
        user = self.get_user(user_id)
        if user:
            user.whatsapp_authenticated = authenticated
            self.save()
            return True
        return False

    def get_stats(self) -> dict:
        total_credits = sum(u.credits for u in self.users.values())
        total_sent = sum(u.total_sent for u in self.users.values())
        total_failed = sum(u.total_failed for u in self.users.values())

        return {
            'total_users': len(self.users),
            'total_admins': sum(1 for u in self.users.values() if u.is_admin),
            'total_credits': total_credits,
            'total_sent': total_sent,
            'total_failed': total_failed,
            'total_tasks': len(self.tasks)
        }

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def parse_vehicle_range(start_rc: str, count: int) -> List[str]:
    start_rc = re.sub(r'[\s\-]', '', start_rc).upper()

    match = re.match(r'([A-Z]{2})(\d{2})([A-Z]{2})(\d+)', start_rc)
    if not match:
        match = re.match(r'([A-Z]{2})(\d{2})(\d+)', start_rc)
        if match:
            prefix = f"{match.group(1)}{match.group(2)}"
            start_num = int(match.group(3))
            num_length = max(4, len(match.group(3)))
            return [f"{prefix}{str(start_num + i).zfill(num_length)}" for i in range(count)]
        raise ValueError(f"Invalid RC format: {start_rc}")

    prefix = f"{match.group(1)}{match.group(2)}{match.group(3)}"
    start_num = int(match.group(4))
    num_length = max(4, len(match.group(4)))

    return [f"{prefix}{str(start_num + i).zfill(num_length)}" for i in range(count)]

async def fetch_vehicle_info(rc_number: str, retry: int = 2) -> Optional[Dict]:
    for attempt in range(retry + 1):
        try:
            url = RC_API_URL.format(rc_number=rc_number)
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data
                    elif response.status == 429:
                        await asyncio.sleep(2 ** attempt)
                    else:
                        break
        except Exception as e:
            if attempt == retry:
                logger.debug(f"API error for {rc_number}: {e}")
            else:
                await asyncio.sleep(1)

    return None

def extract_phone_from_vehicle(vehicle_data: Dict) -> Optional[str]:
    basic_info = vehicle_data.get("basic_info", {})
    phone = basic_info.get("phone", "")
    if phone and phone != "Not Available" and phone != "NA":
        phone = re.sub(r'[^0-9+]', '', phone)
        if len(phone) == 10:
            phone = f"+91{phone}"
        elif len(phone) > 10 and not phone.startswith('+'):
            phone = f"+{phone}"
        return phone

    owner_details = vehicle_data.get("owner_details", {})
    phone = owner_details.get("phone", "")
    if phone and phone != "Not Available" and phone != "NA":
        phone = re.sub(r'[^0-9+]', '', phone)
        if len(phone) == 10:
            phone = f"+91{phone}"
        elif len(phone) > 10 and not phone.startswith('+'):
            phone = f"+{phone}"
        return phone

    return None

def extract_name_from_vehicle(vehicle_data: Dict) -> str:
    basic_info = vehicle_data.get("basic_info", {})
    name = basic_info.get("owner_name", "")

    if name and name != "Not Available":
        name = re.sub(r'[*]+', '', name).strip()
        return name

    owner_details = vehicle_data.get("owner_details", {})
    name = owner_details.get("owner_name", "")
    if name and name != "Not Available":
        name = re.sub(r'[*]+', '', name).strip()
        return name

    return "Vehicle Owner"

def extract_insurance_status(vehicle_data: Dict) -> str:
    insurance = vehicle_data.get("insurance", {})
    status = insurance.get("status", "")

    if status:
        if "Expired" in status:
            expired_days = insurance.get("expired_days_ago", 0)
            return f"Expired ({expired_days} days ago)"
        return status

    validity = vehicle_data.get("validity", {})
    insurance_upto = validity.get("insurance_upto", "")
    if insurance_upto and insurance_upto != "NA":
        return f"Valid until {insurance_upto}"

    return "Unknown"

def generate_progress_bar(current: int, total: int, width: int = 20) -> str:
    if total == 0:
        return "[░░░░░░░░░░░░░░░░░░░░] 0%"

    progress = int((current / total) * width)
    bar = "█" * progress + "░" * (width - progress)
    percentage = (current / total * 100)
    return f"[{bar}] {percentage:.1f}% ({current}/{total})"

def format_credits(credits: int) -> str:
    return f"💎 {credits:,} CREDITS"

def format_time(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds}s"
    elif seconds < 3600:
        minutes = seconds // 60
        secs = seconds % 60
        return f"{minutes}m {secs}s"
    else:
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        return f"{hours}h {minutes}m"

# ============================================================================
# WHATSAPP MANAGER (Optimized for Railway)
# ============================================================================

class WhatsAppManager:
    """Manages WhatsApp Web automation with per-user sessions (HEADLESS MODE FOR VPS)"""

    def __init__(self, db: Database):
        self.db = db
        self.playwright: Optional[Playwright] = None
        self.browser_context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.is_authenticated = False
        self.current_user_id: Optional[int] = None
        self.bot: Optional[Bot] = None
        self._auth_tasks: Dict[int, asyncio.Task] = {}
        self._lock = asyncio.Lock()
        logger.info("✅ WhatsApp Manager initialized")

    async def initialize(self):
        try:
            logger.info("Installing Playwright browsers and dependencies if missing...")
            try:
                subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=False)
                if sys.platform.startswith("linux"):
                    subprocess.run([sys.executable, "-m", "playwright", "install-deps", "chromium"], check=False)
            except Exception as deps_e:
                logger.warning(f"Failed to auto-install dependencies: {deps_e}")

            self.playwright = await async_playwright().start()
            os.makedirs(USER_DATA_DIR, exist_ok=True)
            os.makedirs(APK_STORAGE_DIR, exist_ok=True)
            logger.info("✅ WhatsApp manager ready")
        except Exception as e:
            logger.error(f"❌ Failed to initialize WhatsApp manager: {e}")
            raise

    async def generate_qr_for_user(self, user_id: int) -> Optional[str]:
        async with self._lock:
            try:
                if self.browser_context:
                    await self.browser_context.close()

                user_data_dir = f"{USER_DATA_DIR}/user_{user_id}"
                os.makedirs(user_data_dir, exist_ok=True)

                # Use headless=True for Railway/VPS stability, but we need to capture screenshot
                # Sometimes headless breaks WA web detection. 
                # We use small window size to save RAM.
                self.browser_context = await self.playwright.chromium.launch_persistent_context(
                    user_data_dir=user_data_dir,
                    headless=True, # Changed to True for Railway stability
                    args=[
                        "--disable-blink-features=AutomationControlled",
                        "--disable-infobars",
                        "--no-sandbox",
                        "--disable-dev-shm-usage",
                        "--window-size=1280,720",
                        "--disable-gpu",
                        "--disable-software-rasterizer"
                    ],
                    viewport={"width": 1280, "height": 720}
                )

                self.page = self.browser_context.pages[0] if self.browser_context.pages else await self.browser_context.new_page()

                await self.page.goto("https://web.whatsapp.com", timeout=60000)
                await self.page.wait_for_timeout(8000)

                try:
                    await self.page.wait_for_selector('div[id="pane-side"]', timeout=15000)
                    self.is_authenticated = True
                    self.current_user_id = user_id
                    self.db.set_whatsapp_auth_status(user_id, True)
                    logger.info(f"✅ User {user_id} already authenticated")
                    return None
                except:
                    pass

                qr_element = None
                for attempt in range(3):
                    try:
                        qr_element = await self.page.wait_for_selector('canvas', timeout=30000)
                        if qr_element:
                            break
                    except:
                        logger.warning(f"QR attempt {attempt + 1} failed, retrying...")
                        await self.page.reload()
                        await self.page.wait_for_timeout(5000)

                if not qr_element:
                    screenshot_path = f"debug_screenshot_{user_id}.png"
                    await self.page.screenshot(path=screenshot_path)
                    logger.error(f"QR code not found. Screenshot saved to {screenshot_path}")
                    return None

                qr_screenshot = await qr_element.screenshot()
                qr_path = f"whatsapp_qr_user_{user_id}.png"
                with open(qr_path, "wb") as f:
                    f.write(qr_screenshot)

                logger.info(f"✅ QR code saved to {qr_path}")

                self._auth_tasks[user_id] = asyncio.create_task(self._monitor_login_headless(user_id, qr_path))

                return qr_path

            except Exception as e:
                logger.error(f"❌ QR generation failed for user {user_id}: {e}")
                return None

    async def _monitor_login_headless(self, user_id: int, qr_path: str):
        try:
            await self.page.wait_for_selector('div[id="pane-side"]', timeout=120000)
            self.is_authenticated = True
            self.current_user_id = user_id
            self.db.set_whatsapp_auth_status(user_id, True)

            if self.bot:
                if os.path.exists(qr_path):
                    try:
                        from aiogram.types import FSInputFile
                        photo = FSInputFile(qr_path)
                        await self.bot.send_photo(
                            user_id,
                            photo,
                            caption="✅ *WHATSAPP AUTHENTICATED!* ✅\n\nYour WhatsApp is now connected.\n\nUse `/scan` to start your first campaign!",
                            parse_mode="Markdown"
                        )
                        os.remove(qr_path)
                    except Exception as photo_err:
                        logger.error(f"Failed to send QR photo: {photo_err}")
                        await self.bot.send_message(
                            user_id,
                            "✅ *WHATSAPP AUTHENTICATED!* ✅\n\nYour WhatsApp is now connected.\n\nUse `/scan` to start your first campaign!",
                            parse_mode="Markdown"
                        )
                else:
                    await self.bot.send_message(
                        user_id,
                        "✅ *WHATSAPP AUTHENTICATED!* ✅\n\nYour WhatsApp is now connected.\n\nUse `/scan` to start your first campaign!",
                        parse_mode="Markdown"
                    )

            logger.info(f"✅ User {user_id} successfully authenticated WhatsApp")

        except Exception as e:
            logger.error(f"❌ Login timeout for user {user_id}: {e}")
            if self.bot:
                await self.bot.send_message(
                    user_id,
                    "❌ *WHATSAPP AUTH TIMEOUT* ❌\n\n"
                    "QR code expired. Please use `/auth` again to generate a new QR code.",
                    parse_mode="Markdown"
                )
            if os.path.exists(qr_path):
                os.remove(qr_path)
        finally:
            if user_id in self._auth_tasks:
                del self._auth_tasks[user_id]

    async def send_message(self, phone_number: str, message: str, apk_path: Optional[str] = None) -> Tuple[bool, str]:
        if not self.is_authenticated or not self.page:
            return False, "WhatsApp not authenticated"

        try:
            phone_number = re.sub(r'[^0-9+]', '', phone_number)
            if len(phone_number) == 10:
                phone_number = f"+91{phone_number}"
            elif not phone_number.startswith('+'):
                phone_number = f"+{phone_number}"

            encoded_message = requests.utils.quote(message)
            chat_url = f"https://web.whatsapp.com/send?phone={phone_number}&text={encoded_message}"

            await self.page.goto(chat_url)
            await self.page.wait_for_timeout(4000)

            for attempt in range(3):
                try:
                    send_btn = await self.page.wait_for_selector(
                        'button[data-testid="compose-btn-send"]',
                        timeout=15000
                    )
                    if send_btn:
                        await send_btn.click()
                        await self.page.wait_for_timeout(3000)
                        return True, "Sent"
                except:
                    pass

                try:
                    await self.page.keyboard.press("Enter")
                    await self.page.wait_for_timeout(3000)
                    return True, "Sent"
                except:
                    pass

                await asyncio.sleep(2)

            return False, "Send button not found"

        except Exception as e:
            logger.error(f"Send error to {phone_number}: {e}")
            return False, str(e)[:50]

    async def process_task(self, task: Task, user: User, bot: Bot, chat_id: int):
        try:
            self.bot = bot
            self.db.update_task_status(task.task_id, "scanning")

            rc_numbers = parse_vehicle_range(task.rc_start, task.count)
            total_to_scan = min(len(rc_numbers), MAX_TASK_COUNT)
            rc_numbers = rc_numbers[:total_to_scan]

            targets = []
            progress_msg = await bot.send_message(
                chat_id,
                f"🔍 *SCANNING VEHICLES* 🔍\n\n"
                f"📌 *Range:* `{task.rc_start}` → `+{total_to_scan}`\n"
                f"📊 *Total:* {total_to_scan} vehicles\n"
                f"⏱ *Status:* Scanning in progress...",
                parse_mode="Markdown"
            )

            for i, rc in enumerate(rc_numbers):
                if i % 20 == 0 and i > 0:
                    try:
                        progress_bar = generate_progress_bar(i, total_to_scan)
                        await progress_msg.edit_text(
                            f"🔍 *SCANNING VEHICLES* 🔍\n\n"
                            f"📌 *Range:* `{task.rc_start}` → `+{total_to_scan}`\n"
                            f"📊 *Progress:* {progress_bar}\n"
                            f"🕵️ *Found:* {len(targets)} numbers\n"
                            f"⏱ *Remaining:* {total_to_scan - i} vehicles",
                            parse_mode="Markdown"
                        )
                    except Exception as e:
                        logger.debug(f"Progress update error: {e}")

                vehicle_data = await fetch_vehicle_info(rc)

                if vehicle_data and vehicle_data.get("status") == "success":
                    phone = extract_phone_from_vehicle(vehicle_data)
                    if phone:
                        targets.append({
                            "rc": rc,
                            "phone": phone,
                            "owner": extract_name_from_vehicle(vehicle_data),
                            "insurance_status": extract_insurance_status(vehicle_data)
                        })

                await asyncio.sleep(random.uniform(SCAN_DELAY_MIN, SCAN_DELAY_MAX))

            task.targets_found = len(targets)
            self.db.update_task_status(task.task_id, "sending", targets_found=len(targets))

            if not targets:
                await bot.send_message(
                    chat_id,
                    f"❌ *NO NUMBERS FOUND* ❌\n\n"
                    f"📋 *Task ID:* `{task.task_id}`\n"
                    f"📌 *Range:* {task.rc_start} (+{total_to_scan})\n\n"
                    f"No phone numbers found in the scanned range.",
                    parse_mode="Markdown"
                )
                self.db.update_task_status(task.task_id, "completed")
                return

            required_credits = len(targets) * 2 # Just for display, not deducted
            if user.credits < required_credits:
                await bot.send_message(
                    chat_id,
                    f"❌ *INSUFFICIENT CREDITS* ❌\n\n"
                    f"💰 *Balance:* {format_credits(user.credits)}\n"
                    f"💸 *Required:* {format_credits(required_credits)}\n"
                    f"🕵️ *Targets:* {len(targets)}",
                    parse_mode="Markdown"
                )
                self.db.update_task_status(task.task_id, "failed")
                return

            await progress_msg.edit_text(
                f"🚀 *SENDING MESSAGES* 🚀\n\n"
                f"📊 *Targets:* {len(targets)}\n"
                f"⏱ *Speed:* ~{MESSAGE_DELAY_MIN}-{MESSAGE_DELAY_MAX}s/message\n\n"
                f"Sending now...",
                parse_mode="Markdown"
            )

            sent_count = 0
            failed_count = 0
            
            for idx, target in enumerate(targets):
                message_template = user.custom_message if user.custom_message else random.choice(PRESET_MESSAGES)
                message = message_template.format(
                    rc_number=target["rc"],
                    owner_name=target["owner"],
                    insurance_status=target["insurance_status"],
                    apk_link=f"https://t.me/{bot.username}" if bot.username else "Link"
                )

                success, msg = await self.send_message(target["phone"], message)
                
                if success:
                    sent_count += 1
                    user.total_sent += 1
                    # No credit deduction
                else:
                    failed_count += 1
                    user.total_failed += 1
                
                delay = random.uniform(MESSAGE_DELAY_MIN, MESSAGE_DELAY_MAX)
                await asyncio.sleep(delay)

                if (idx + 1) % 10 == 0:
                    try:
                        await progress_msg.edit_text(
                            f"🚀 *SENDING MESSAGES* 🚀\n\n"
                            f"📊 *Targets:* {len(targets)}\n"
                            f"✅ *Sent:* {sent_count}\n"
                            f"❌ *Failed:* {failed_count}\n"
                            f"⏱ *Next in:* {delay:.1f}s",
                            parse_mode="Markdown"
                        )
                    except:
                        pass

            task.messages_sent = sent_count
            task.messages_failed = failed_count
            self.db.update_task_status(task.task_id, "completed", messages_sent=sent_count, messages_failed=failed_count)
            
            final_msg = f"✅ *TASK COMPLETED* ✅\n\n" \
                        f"📋 *Task ID:* `{task.task_id}`\n" \
                        f"📌 *Range:* {task.rc_start} (+{task.count})\n" \
                        f"📊 *Targets Found:* {len(targets)}\n" \
                        f"✅ *Sent:* {sent_count}\n" \
                        f"❌ *Failed:* {failed_count}\n" \
                        f"💾 *Result:* Saved"
            
            await bot.send_message(chat_id, final_msg, parse_mode="Markdown")

        except Exception as e:
            logger.error(f"❌ Task processing error: {e}")
            self.db.update_task_status(task.task_id, "failed", error_message=str(e))
            await bot.send_message(chat_id, f"❌ *TASK FAILED* ❌\n\n*Error:* {str(e)}", parse_mode="Markdown")

# ============================================================================
# MAIN BOT LOGIC
# ============================================================================

dp = Dispatcher()
storage = MemoryStorage()
db = Database()
wp_manager = WhatsAppManager(db)

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    user = db.add_user(message.from_user.id, message.from_user.username, message.from_user.first_name)
    
    welcome_msg = f"""
👋 *Welcome to AXIOM SPREADER v5.0*

👤 *User:* @{message.from_user.username or 'Anonymous'}
💰 *Credits:* Unlimited
🚀 *Status:* Active

*Commands:*
/auth - Connect WhatsApp
/scan - Start Campaign
/stats - View Stats
/help - Help
"""
    await message.answer(welcome_msg, parse_mode="Markdown")

@dp.message(Command("auth"))
async def cmd_auth(message: types.Message):
    user = db.get_user(message.from_user.id)
    if not user:
        user = db.add_user(message.from_user.id)
        
    if user.whatsapp_authenticated:
        await message.answer("✅ You are already authenticated!")
        return

    qr_path = await wp_manager.generate_qr_for_user(message.from_user.id)
    if qr_path:
        photo = FSInputFile(qr_path)
        await message.answer_photo(photo, caption="📱 *Scan this QR Code to Connect WhatsApp*\n\nOpen WhatsApp > Linked Devices > Link a Device", parse_mode="Markdown")
        os.remove(qr_path)
    else:
        await message.answer("❌ Failed to generate QR. Try again later.")

@dp.message(Command("scan"))
async def cmd_scan(message: types.Message):
    user = db.get_user(message.from_user.id)
    if not user:
        user = db.add_user(message.from_user.id)
        
    if not user.whatsapp_authenticated:
        await message.answer("❌ Please authenticate WhatsApp first using `/auth`")
        return

    # Simple parsing of command args
    args = message.text.split()
    if len(args) < 3:
        await message.answer("📌 *Usage:* /scan RC_START COUNT\nExample: /scan MH12AB1234 10")
        return

    rc_start = args[1]
    try:
        count = int(args[2])
    except ValueError:
        await message.answer("❌ Count must be a number.")
        return

    task = db.create_task(user.user_id, rc_start, count)
    
    # Start task in background
    asyncio.create_task(wp_manager.process_task(task, user, bot, message.chat.id))
    
    await message.answer(f"🚀 *Task Started!* 🚀\n\n📋 *Task ID:* `{task.task_id}`\n📌 *Range:* {rc_start} (+{count})\n\nCheck back for results.")

@dp.message(Command("stats"))
async def cmd_stats(message: types.Message):
    stats = db.get_stats()
    user = db.get_user(message.from_user.id)
    
    user_stats = f"""
📊 *User Stats*

👤 *ID:* {message.from_user.id}
📤 *Total Sent:* {user.total_sent if user else 0}
❌ *Total Failed:* {user.total_failed if user else 0}
📅 *Joined:* {user.join_date.strftime('%Y-%m-%d') if user else 'N/A'}
"""
    await message.answer(user_stats, parse_mode="Markdown")

@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    help_msg = """
📘 *AXIOM SPREADER v5.0 Help*

/auth - Connect your WhatsApp via QR
/scan RC_START COUNT - Start a spam campaign
  Example: /scan MH12AB1234 50
/stats - View your sending stats
/help - Show this help menu

*Tips:*
• Ensure you have a valid WhatsApp account.
• Don't spam too fast to avoid bans.
• APK link is automatically added to messages.
"""
    await message.answer(help_msg, parse_mode="Markdown")

async def main():
    await wp_manager.initialize()
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        traceback.print_exc()