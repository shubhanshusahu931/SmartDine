/**
 * SmartDine Real-Time WebSockets Client & Sound Dispatcher
 */

class SmartDineSocket {
  constructor(restaurantId, options = {}) {
    this.restaurantId = restaurantId;
    this.role = options.role || "guest";
    this.orderId = options.orderId || null;
    this.tableId = options.tableId || null;
    this.identifier = options.identifier || null;

    this.socket = null;
    this.listeners = {};
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 20;
    this.reconnectDelay = 2000;
    this.isClosedManually = false;
    this.pingInterval = null;

    this.initAudio();
    this.connect();
  }

  initAudio() {
    // Web Audio synthesizer for alert chimes without external mp3 dependencies
    this.audioCtx = null;
    try {
      const AudioContext = window.AudioContext || window.webkitAudioContext;
      if (AudioContext) {
        this.audioCtx = new AudioContext();
      }
    } catch (e) {
      console.warn("Web Audio not supported:", e);
    }
  }

  playChime(type = "order") {
    if (!this.audioCtx) return;
    try {
      if (this.audioCtx.state === "suspended") {
        this.audioCtx.resume();
      }
      const osc = this.audioCtx.createOscillator();
      const gain = this.audioCtx.createGain();

      osc.connect(gain);
      gain.connect(this.audioCtx.destination);

      const now = this.audioCtx.currentTime;
      if (type === "order") {
        // High 2-tone melodic chime
        osc.frequency.setValueAtTime(587.33, now); // D5
        osc.frequency.setValueAtTime(880.00, now + 0.12); // A5
        gain.gain.setValueAtTime(0.3, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.45);
        osc.start(now);
        osc.stop(now + 0.45);
      } else if (type === "alert") {
        // Warning 3-tone chime for waiter call
        osc.frequency.setValueAtTime(440.00, now);
        osc.frequency.setValueAtTime(659.25, now + 0.1);
        osc.frequency.setValueAtTime(880.00, now + 0.2);
        gain.gain.setValueAtTime(0.4, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.5);
        osc.start(now);
        osc.stop(now + 0.5);
      }
    } catch (e) {
      console.warn("Audio chime error:", e);
    }
  }

  connect() {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    let wsUrl = `${protocol}//${window.location.host}/ws/restaurant/${this.restaurantId}?role=${this.role}`;
    
    if (this.orderId) wsUrl += `&order_id=${this.orderId}`;
    if (this.tableId) wsUrl += `&table_id=${this.tableId}`;
    if (this.identifier) wsUrl += `&identifier=${this.identifier}`;

    console.log("[WebSocket] Connecting to:", wsUrl);
    this.socket = new WebSocket(wsUrl);

    this.socket.onopen = () => {
      console.log("[WebSocket] Connected successfully");
      this.reconnectAttempts = 0;
      this.startHeartbeat();
      this.dispatch("ws_connected", { status: "connected" });
    };

    this.socket.onmessage = (event) => {
      try {
        const payload = JSON.parse(event.data);
        const { event: eventName, data } = payload;
        console.log("[WebSocket Event]:", eventName, data);

        // Sound triggers
        if (eventName === "new_order") {
          this.playChime("order");
        } else if (eventName === "waiter_called" || eventName === "bill_requested") {
          this.playChime("alert");
        }

        this.dispatch(eventName, data);
      } catch (err) {
        console.error("[WebSocket Parse Error]:", err);
      }
    };

    this.socket.onclose = () => {
      console.log("[WebSocket] Disconnected");
      this.stopHeartbeat();
      this.dispatch("ws_disconnected", { status: "disconnected" });

      if (!this.isClosedManually) {
        this.scheduleReconnect();
      }
    };

    this.socket.onerror = (err) => {
      console.error("[WebSocket Error]:", err);
      this.socket.close();
    };
  }

  startHeartbeat() {
    this.pingInterval = setInterval(() => {
      if (this.socket && this.socket.readyState === WebSocket.OPEN) {
        this.socket.send(JSON.stringify({ action: "ping" }));
      }
    }, 25000);
  }

  stopHeartbeat() {
    if (this.pingInterval) {
      clearInterval(this.pingInterval);
      this.pingInterval = null;
    }
  }

  scheduleReconnect() {
    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++;
      const delay = Math.min(this.reconnectDelay * Math.pow(1.5, this.reconnectAttempts), 15000);
      console.log(`[WebSocket] Reconnecting in ${Math.round(delay / 1000)}s (attempt ${this.reconnectAttempts})...`);
      setTimeout(() => this.connect(), delay);
    }
  }

  on(eventName, callback) {
    if (!this.listeners[eventName]) {
      this.listeners[eventName] = [];
    }
    this.listeners[eventName].push(callback);
  }

  dispatch(eventName, data) {
    if (this.listeners[eventName]) {
      this.listeners[eventName].forEach((cb) => {
        try {
          cb(data);
        } catch (e) {
          console.error(`Error in listener for ${eventName}:`, e);
        }
      });
    }
  }

  disconnect() {
    this.isClosedManually = true;
    this.stopHeartbeat();
    if (this.socket) {
      this.socket.close();
    }
  }
}
