import json
import logging
from typing import Dict, List, Optional
from fastapi import WebSocket

logger = logging.getLogger("smartdine.websocket")

class ConnectionManager:
    def __init__(self):
        # restaurant_id -> List of connection dicts: {"ws": WebSocket, "role": role, "identifier": id}
        self.restaurant_connections: Dict[int, List[dict]] = {}
        # order_id -> List of WebSockets
        self.order_trackers: Dict[int, List[WebSocket]] = {}
        # table_id -> List of WebSockets
        self.table_trackers: Dict[int, List[WebSocket]] = {}

    async def connect(
        self,
        websocket: WebSocket,
        restaurant_id: int,
        role: str = "guest",
        identifier: Optional[str] = None
    ):
        await websocket.accept()
        if restaurant_id not in self.restaurant_connections:
            self.restaurant_connections[restaurant_id] = []
        self.restaurant_connections[restaurant_id].append({
            "ws": websocket,
            "role": role,
            "identifier": identifier
        })
        logger.info(f"WebSocket connected: restaurant={restaurant_id}, role={role}, identifier={identifier}")

    def disconnect(self, websocket: WebSocket, restaurant_id: int):
        if restaurant_id in self.restaurant_connections:
            self.restaurant_connections[restaurant_id] = [
                c for c in self.restaurant_connections[restaurant_id] if c["ws"] != websocket
            ]
            if not self.restaurant_connections[restaurant_id]:
                del self.restaurant_connections[restaurant_id]
        
        # Clean from order trackers
        for oid in list(self.order_trackers.keys()):
            self.order_trackers[oid] = [ws for ws in self.order_trackers[oid] if ws != websocket]
            if not self.order_trackers[oid]:
                del self.order_trackers[oid]

        # Clean from table trackers
        for tid in list(self.table_trackers.keys()):
            self.table_trackers[tid] = [ws for ws in self.table_trackers[tid] if ws != websocket]
            if not self.table_trackers[tid]:
                del self.table_trackers[tid]

        logger.info(f"WebSocket disconnected from restaurant={restaurant_id}")

    async def register_order_tracker(self, websocket: WebSocket, order_id: int):
        if order_id not in self.order_trackers:
            self.order_trackers[order_id] = []
        if websocket not in self.order_trackers[order_id]:
            self.order_trackers[order_id].append(websocket)

    async def register_table_tracker(self, websocket: WebSocket, table_id: int):
        if table_id not in self.table_trackers:
            self.table_trackers[table_id] = []
        if websocket not in self.table_trackers[table_id]:
            self.table_trackers[table_id].append(websocket)

    async def broadcast_to_restaurant(
        self,
        restaurant_id: int,
        event: str,
        data: dict,
        target_roles: Optional[List[str]] = None
    ):
        """
        Broadcasts event to users in a restaurant.
        target_roles: filter by roles (e.g. ['kitchen_staff', 'restaurant_admin'])
        """
        if restaurant_id not in self.restaurant_connections:
            return
        
        payload = json.dumps({
            "event": event,
            "data": data
        }, default=str)

        dead_connections = []
        for conn in self.restaurant_connections[restaurant_id]:
            if target_roles is None or conn["role"] in target_roles or conn["role"] == "restaurant_admin":
                try:
                    await conn["ws"].send_text(payload)
                except Exception as e:
                    logger.warning(f"Error sending ws payload: {e}")
                    dead_connections.append(conn["ws"])

        for dead in dead_connections:
            self.disconnect(dead, restaurant_id)

    async def broadcast_to_order(self, order_id: int, event: str, data: dict):
        if order_id not in self.order_trackers:
            return
        payload = json.dumps({"event": event, "data": data}, default=str)
        dead = []
        for ws in self.order_trackers[order_id]:
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        for d in dead:
            if order_id in self.order_trackers and d in self.order_trackers[order_id]:
                self.order_trackers[order_id].remove(d)

    async def broadcast_to_table(self, table_id: int, event: str, data: dict):
        if table_id not in self.table_trackers:
            return
        payload = json.dumps({"event": event, "data": data}, default=str)
        dead = []
        for ws in self.table_trackers[table_id]:
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        for d in dead:
            if table_id in self.table_trackers and d in self.table_trackers[table_id]:
                self.table_trackers[table_id].remove(d)

ws_manager = ConnectionManager()
