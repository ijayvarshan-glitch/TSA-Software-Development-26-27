# Continuous event stream between backend and frontend (using WebSockets)
from __future__ import annotations
import json, re
from uuid import UUID
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from ..config import CORS_ORIGINS, DOCUMENTS_DIR
from ..services.teaching_presenter import attach_teaching_steps
router = APIRouter()

def _load_lesson(lesson_id: str):
    try: safe_id = str(UUID(lesson_id))
    except ValueError: return None
    path = DOCUMENTS_DIR / safe_id / "lesson.json"
    if not path.is_file(): return None
    try: return attach_teaching_steps(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError): return None


@router.websocket("/ws/classroom/{lesson_id}")
async def classroom_connection(websocket: WebSocket, lesson_id: str):
    origin = websocket.headers.get("origin")
    if origin and origin not in CORS_ORIGINS:
        await websocket.close(code=1008); return
    lesson = _load_lesson(lesson_id)
    if lesson is None:
        await websocket.close(code=1008, reason="Lesson not found"); return
    await websocket.accept()
    progress_path = DOCUMENTS_DIR / str(UUID(lesson_id)) / "progress.json"
    try: saved = json.loads(progress_path.read_text(encoding="utf-8")) if progress_path.is_file() else {}
    except (OSError, json.JSONDecodeError): saved = {}
    scenes = lesson.get("scenes", [])
    scene_index = max(0, min(int(saved.get("scene_index", 0)), len(scenes)))
    step_index = max(0, int(saved.get("step_index", 0)))
    paused = False
    def save():
        progress_path.parent.mkdir(parents=True, exist_ok=True)
        progress_path.write_text(json.dumps({"scene_index":scene_index,"step_index":step_index}), encoding="utf-8")
    async def send_step():
        nonlocal scene_index, step_index

        while scene_index < len(scenes):
            scene = scenes[scene_index]
            steps = scene.get("teaching_steps", [])

            if step_index < len(steps):
                await websocket.send_json({
                    "type": "teaching_step",
                    "scene_id": scene.get("id"),
                    "scene_index": scene_index,
                    "scene_count": len(scenes),
                    "step_index": step_index,
                    "sequence": f"{scene_index}:{step_index}",
                    "step": steps[step_index]
                })
                return

            scene_index += 1
            step_index = 0
            save()

        save()
        await websocket.send_json({
            "type": "lesson_finished",
            "lesson_id": lesson_id
        })
    try:
        await websocket.send_json({"type":"connection_ready","lesson_id":lesson_id,"scene_index":scene_index,"step_index":step_index})
        while True:
            message = await websocket.receive_json(); event = message.get("type")
            if event == "start_lesson":
                await websocket.send_json({"type":"lesson_started","lesson_id":lesson_id,"title":lesson.get("title")})
                restored=[]
                for i, scene in enumerate(scenes):
                    steps=scene.get("teaching_steps",[])
                    count=len(steps) if i<scene_index else step_index if i==scene_index else 0
                    restored.extend(step.get("board") for step in steps[:count] if step.get("board"))
                await websocket.send_json({"type":"board_restore","blocks":restored}); await send_step()
            elif event == "step_completed" and not paused:
                step_index += 1
                save()
                await send_step()
            elif event == "pause_lesson":
                paused=True; await websocket.send_json({"type":"tutor_status","status":"paused"})
            elif event == "resume_lesson":
                paused=False; await websocket.send_json({"type":"tutor_status","status":"speaking"}); await send_step()
            elif event == "interrupt_tutor":
                paused=True; await websocket.send_json({"type":"tutor_status","status":"paused"})
            elif event == "recover_state":
                await websocket.send_json({
                    "type": "state_recovered",
                    "scene_index": scene_index,
                    "step_index": step_index,
                    "paused": paused
                })
    except WebSocketDisconnect: save()
    
    except (ValueError, TypeError, OSError):
        save()
        try: await websocket.send_json({"type":"error","message":"The classroom encountered an invalid event."})
        except Exception: pass
