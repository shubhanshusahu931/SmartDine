import json
import logging
from typing import Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from app.websocket.manager import ws_manager

logger = logging.getLogger("smartdine.ws_router")
router = APIRouter(prefix="/ws", tags=["Real-Time WebSockets"])

@router.websocket("/restaurant/{restaurant_id}")
async def websocket_restaurant_endpoint(
    websocket: WebSocket,
    restaurant_id: int,
    role: str = Query(default="guest"),
    identifier: Optional[str] = Query(default=None),
    order_id: Optional[int] = Query(default=None),
    table_id: Optional[int] = Query(default=None)
):
    await ws_manager.connect(
        websocket=websocket,
        restaurant_id=restaurant_id,
        role=role,
        identifier=identifier
    )

    if order_id:
        await ws_manager.register_order_tracker(websocket, order_id)
    if table_id:
        await ws_manager.register_table_tracker(websocket, table_id)

    # Initial acknowledgement
    try:
        await websocket.send_text(json.dumps({
            "event": "connected",
            "data": {
                "restaurant_id": restaurant_id,
                "role": role,
                "status": "online"
            }
        }))

        while True:
            raw_data = await websocket.receive_text()
            try:
                msg = json.loads(raw_data)
                if msg.get("action") == "ping":
                    await websocket.send_text(json.dumps({"event": "pong"}))
            except Exception:
                pass
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, restaurant_id)
        logger.info(f"Client disconnected from ws: restaurant={restaurant_id}, role={role}")
    except Exception as e:
        ws_manager.disconnect(websocket, restaurant_id)
        logger.warning(f"WebSocket connection error: {e}")
