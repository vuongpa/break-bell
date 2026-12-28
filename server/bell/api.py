from __future__ import annotations

import hashlib
import hmac
import os
import re
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, File, Form, Header, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .data_service import BellDataService, bell_data
from .domain import BELL_ID_PATTERN, MAX_BELL_BYTES, MAX_MESSAGE, Device, Holiday, Settings, ValidationError
from .gateways import SpeechUnavailable, TextToSpeechGateway, YouTubeOEmbedGateway
from .services import BellLibraryService, BoardService, DeviceService, FavouriteService, OFFLINE_AFTER, QueueOrderService, ScheduleService, SongOrderService, utcnow

ADMIN_COOKIE = "bell_admin"
WEB = Path(__file__).with_name("web")


def admin_token() -> str | None:
    password = os.environ.get("ADMIN_PASSWORD")
    return hmac.new(password.encode(), b"school-bell-admin", hashlib.sha256).hexdigest() if password else None


def data() -> BellDataService:
    return bell_data()


Data = Annotated[BellDataService, Depends(data)]


def require_admin(request: Request) -> None:
    token = admin_token()
    cookie = request.cookies.get(ADMIN_COOKIE, "")
    if not token or not hmac.compare_digest(cookie, token):
        raise HTTPException(401, "Sign in as admin first")


def require_device(store: Data, authorization: Annotated[str, Header()] = "") -> Device:
    device = DeviceService(store).authenticate(authorization.removeprefix("Bearer ").strip())
    if not device:
        raise HTTPException(401, "This player isn't paired or was removed")
    return device


def client_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    ip = forwarded or (request.client.host if request.client else "local")
    return hashlib.sha256(ip.encode()).hexdigest()[:16]


MAX_VOICE_SAMPLE = 10 * 1024 * 1024


async def speech(text: str, voice: str) -> Response:
    text = text.strip()
    if not text or len(text) > MAX_MESSAGE:
        raise HTTPException(400, "The message is empty or too long")
    try:
        audio = await TextToSpeechGateway().synthesize(text, voice)
    except SpeechUnavailable as error:
        raise HTTPException(502, str(error)) from error
    return Response(audio, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})


class OrderBody(BaseModel):
    link: str = Field(max_length=500)
    requester: str = Field(max_length=200)
    dedication: str = Field(default="", max_length=500)
    break_id: str = Field(default="", max_length=80)


class FavouriteBody(BaseModel):
    link: str = Field(max_length=500)
    requester: str = Field(default="", max_length=200)


class LoginBody(BaseModel):
    password: str


class MoveBody(BaseModel):
    direction: int = Field(ge=-1, le=1)


class NameBody(BaseModel):
    name: str = Field(max_length=200)


class TimeBody(BaseModel):
    time: str = Field(default="", max_length=10)


class PairBody(BaseModel):
    code: str = Field(max_length=20)


class HeartbeatBody(BaseModel):
    client_time: str | None = None
    app_version: str = ""
    now_playing: str = ""


class PlayedBody(BaseModel):
    request_id: str
    schedule_id: str
    starts_on: str


class SpeechBody(BaseModel):
    text: str


public = APIRouter(prefix="/api")
admin = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])
device = APIRouter(prefix="/api/device")


@public.get("/board")
def board(store: Data) -> dict:
    return BoardService(store).public_board(utcnow())


@public.post("/orders", status_code=201)
async def order(body: OrderBody, request: Request, store: Data) -> dict:
    song = await SongOrderService(store, YouTubeOEmbedGateway()).order(
        body.link, body.requester, body.dedication, client_key(request), body.break_id
    )
    return song.to_dict()


@public.get("/favourites")
def favourites(store: Data) -> dict:
    return {"favourites": [favourite.to_dict() for favourite in store.favourites()]}


@public.post("/favourites", status_code=201)
async def add_favourite(body: FavouriteBody, request: Request, store: Data) -> dict:
    favourite = await FavouriteService(store, YouTubeOEmbedGateway()).add(body.link, body.requester, client_key(request))
    return favourite.to_dict()


@public.delete("/favourites/{video_id}")
def remove_favourite(video_id: str, store: Data) -> dict:
    store.delete_favourite(video_id)
    return {"ok": True}


@public.post("/session")
def login(body: LoginBody, response: Response) -> dict:
    password = os.environ.get("ADMIN_PASSWORD") or ""
    if not password or not hmac.compare_digest(body.password, password):
        raise HTTPException(401, "Wrong password")
    response.set_cookie(
        ADMIN_COOKIE,
        admin_token() or "",
        httponly=True,
        samesite="lax",
        secure=bool(os.environ.get("VERCEL")),
        max_age=60 * 60 * 24 * 30,
    )
    return {"ok": True}


@public.delete("/session")
def logout(response: Response) -> dict:
    response.delete_cookie(ADMIN_COOKIE)
    return {"ok": True}


@admin.get("/board")
def admin_board(store: Data) -> dict:
    return BoardService(store).admin_board(utcnow())


@admin.put("/schedules/bell")
def apply_bell_to_all(body: dict, store: Data) -> dict:
    bell_id = body.get("bell_id")
    if not isinstance(bell_id, str) or (bell_id and not BELL_ID_PATTERN.match(bell_id)):
        raise ValidationError("Pick a bell from the Sound page first")
    return {"ok": True, "applied": ScheduleService(store).apply_bell(bell_id)}


@admin.put("/schedules/{schedule_id}")
def save_schedule(schedule_id: str, body: dict, store: Data) -> dict:
    return ScheduleService(store).save(body, None if schedule_id == "new" else schedule_id).to_dict()


@admin.delete("/schedules/{schedule_id}")
def delete_schedule(schedule_id: str, store: Data) -> dict:
    store.delete_schedule(schedule_id)
    return {"ok": True}


@admin.put("/holidays")
def save_holiday(body: dict, store: Data) -> dict:
    holiday = Holiday.parse(body)
    store.save_holiday(holiday)
    return holiday.to_dict()


@admin.delete("/holidays/{day}")
def delete_holiday(day: str, store: Data) -> dict:
    store.delete_holiday(day)
    return {"ok": True}


@admin.put("/settings")
def save_settings(body: dict, store: Data) -> dict:
    settings = Settings.parse(body, store.settings())
    store.save_settings(settings)
    return settings.to_dict()


@admin.delete("/queue/{request_id}")
def remove_request(request_id: str, store: Data) -> dict:
    store.remove_request(request_id)
    return {"ok": True}


@admin.post("/queue/{request_id}/move")
def move_request(request_id: str, body: MoveBody, store: Data) -> dict:
    QueueOrderService(store).move(request_id, body.direction, utcnow())
    return {"ok": True}


@admin.get("/voices")
async def list_voices() -> dict:
    try:
        voices = await TextToSpeechGateway().voices()
    except SpeechUnavailable as error:
        raise HTTPException(502, str(error)) from error
    return {"voices": [v.__dict__ for v in voices]}


@admin.post("/voices", status_code=201)
async def add_voice(name: Annotated[str, Form(max_length=60)], file: Annotated[UploadFile, File()]) -> dict:
    label = name.strip()
    if not label:
        raise HTTPException(400, "Give the voice a name")
    audio = await file.read(MAX_VOICE_SAMPLE + 1)
    if not audio:
        raise HTTPException(400, "The recording is empty")
    if len(audio) > MAX_VOICE_SAMPLE:
        raise HTTPException(413, "The recording is larger than 10 MB")
    try:
        voice = await TextToSpeechGateway().add_voice(label, file.filename or "sample.wav", audio)
    except SpeechUnavailable as error:
        raise HTTPException(502, str(error)) from error
    return voice.__dict__


@admin.delete("/voices/{voice_id}")
async def delete_voice(voice_id: str, store: Data) -> dict:
    try:
        await TextToSpeechGateway().delete_voice(voice_id)
    except SpeechUnavailable as error:
        raise HTTPException(502, str(error)) from error
    settings = store.settings()
    if settings.voice == voice_id:
        settings.voice = ""
        store.save_settings(settings)
    return {"ok": True}


def bell_response(store: BellDataService, bell_id: str) -> Response:
    sound = BellLibraryService(store).sound(bell_id)
    if not sound:
        raise HTTPException(404, "That bell was removed")
    return Response(sound.audio, media_type=sound.content_type, headers={"Cache-Control": "private, max-age=31536000, immutable"})


@admin.get("/bells/{bell_id}")
def admin_bell(bell_id: str, store: Data) -> Response:
    return bell_response(store, bell_id)


@admin.post("/bells", status_code=201)
async def add_bell(file: Annotated[UploadFile, File()], store: Data) -> dict:
    audio = await file.read(MAX_BELL_BYTES + 1)
    sound = BellLibraryService(store).add(file.filename or "", file.content_type or "", audio)
    return {"id": sound.id, "name": sound.name}


@admin.delete("/bells/{bell_id}")
def remove_bell(bell_id: str, store: Data) -> dict:
    BellLibraryService(store).remove(bell_id)
    return {"ok": True}


@admin.post("/devices", status_code=201)
def create_device(body: NameBody, store: Data) -> dict:
    created = DeviceService(store).create(body.name)
    return {"id": created.id, "name": created.name, "pairing_code": created.pairing_code}


@admin.post("/devices/{device_id}/pairing-code")
def new_pairing_code(device_id: str, store: Data) -> dict:
    found = store.device(device_id)
    if not found or found.token_hash:
        raise HTTPException(404, "No unpaired player with that id")
    return {"pairing_code": DeviceService(store).issue_pairing_code(found)}


@admin.put("/devices/{device_id}/times/{schedule_id}")
def set_device_time(device_id: str, schedule_id: str, body: TimeBody, store: Data) -> dict:
    found = store.device(device_id)
    if not found:
        raise HTTPException(404, "No player with that id")
    return DeviceService(store).set_time(found, schedule_id, body.time).public_dict(utcnow(), OFFLINE_AFTER)


@admin.delete("/devices/{device_id}")
def delete_device(device_id: str, store: Data) -> dict:
    found = store.device(device_id)
    if found:
        store.delete_device(found)
    return {"ok": True}


@admin.get("/speech")
async def admin_speech(text: str, store: Data, voice: str | None = None) -> Response:
    return await speech(text, store.settings().voice if voice is None else voice)


@device.post("/pair")
def pair(body: PairBody, store: Data) -> dict:
    paired, token = DeviceService(store).pair(body.code)
    return {"device_id": paired.id, "name": paired.name, "token": token}


@device.post("/heartbeat")
def heartbeat(body: HeartbeatBody, store: Data, me: Annotated[Device, Depends(require_device)]) -> dict:
    return DeviceService(store).heartbeat(me, body.client_time, body.app_version, body.now_playing)


@device.get("/program")
def program(store: Data, me: Annotated[Device, Depends(require_device)]) -> dict:
    return DeviceService(store).program(me, utcnow())


@device.post("/played")
def played(body: PlayedBody, store: Data, me: Annotated[Device, Depends(require_device)]) -> dict:
    return {"claimed": DeviceService(store).played(me, body.request_id, body.schedule_id, body.starts_on)}


@device.get("/bells/{bell_id}")
def device_bell(bell_id: str, store: Data, me: Annotated[Device, Depends(require_device)]) -> Response:
    return bell_response(store, bell_id)


@device.post("/speech")
async def device_speech(body: SpeechBody, store: Data, me: Annotated[Device, Depends(require_device)]) -> Response:
    return await speech(body.text, store.settings().voice)


def create_app() -> FastAPI:
    app = FastAPI(title="Break Bell", docs_url=None, redoc_url=None)

    @app.exception_handler(ValidationError)
    async def validation_error(_: Request, error: ValidationError) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=400)

    app.include_router(public)
    app.include_router(admin)
    app.include_router(device)

    @app.get("/", include_in_schema=False)
    def request_page() -> FileResponse:
        return FileResponse(WEB / "request.html")

    @app.get("/favourites", include_in_schema=False)
    def favourites_page() -> FileResponse:
        return FileResponse(WEB / "favourites.html")

    @app.get("/admin", include_in_schema=False)
    def admin_page() -> FileResponse:
        return FileResponse(WEB / "admin.html")

    @app.get("/play/{video_id}", include_in_schema=False)
    def play_page(video_id: str) -> FileResponse:
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            raise HTTPException(404, "Unknown video")
        return FileResponse(WEB / "play.html")

    app.mount("/", StaticFiles(directory=WEB), name="web")
    return app
