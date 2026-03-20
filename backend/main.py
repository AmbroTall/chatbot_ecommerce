from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import json, os, re, uuid
from anthropic import Anthropic

app = FastAPI(title="WideStep AI Agent API")

_origins_env = os.environ.get("ALLOWED_ORIGINS", "*")
ALLOWED_ORIGINS = _origins_env.split(",") if _origins_env != "*" else ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

client = Anthropic()

# Load catalog
with open("catalog.json") as f:
    CATALOG = json.load(f)

# In-memory sessions & CRM tags
SESSIONS: dict = {}
CRM_STORE: dict = {}

# ─── Tool Definitions ────────────────────────────────────────────────────────

TOOLS = [
    {
        "name": "search_products",
        "description": "Search for wide-fit shoes by width, category, use case, brand, or features.",
        "input_schema": {
            "type": "object",
            "properties": {
                "width": {"type": "string", "description": "Width: 2E, 4E, 6E, 8E"},
                "category": {"type": "string", "description": "trainers, boots, slippers, hiking, sandals, safety"},
                "use_case": {"type": "string", "description": "walking, casual, diabetic, hiking, work, travel"},
                "brand": {"type": "string", "description": "New Balance, Skechers, DB Shoes, Nike"},
                "diabetic_friendly": {"type": "boolean"},
                "max_price": {"type": "number"}
            },
            "required": []
        }
    },
    {
        "name": "check_stock",
        "description": "Check real-time stock for a specific product, width, and UK shoe size.",
        "input_schema": {
            "type": "object",
            "properties": {
                "product_id": {"type": "string"},
                "width": {"type": "string"},
                "uk_size": {"type": "string", "description": "e.g. UK8, UK9, UK10"}
            },
            "required": ["product_id", "width", "uk_size"]
        }
    },
    {
        "name": "build_cart",
        "description": "Build a cart and return a checkout link with the correct variant pre-selected.",
        "input_schema": {
            "type": "object",
            "properties": {
                "product_id": {"type": "string"},
                "width": {"type": "string"},
                "uk_size": {"type": "string"}
            },
            "required": ["product_id", "width", "uk_size"]
        }
    },
    {
        "name": "get_order_status",
        "description": "Look up order status by order ID or email address.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string"},
                "email": {"type": "string"}
            },
            "required": []
        }
    },
    {
        "name": "trigger_back_in_stock",
        "description": "Register customer for back-in-stock notification for a specific product/width/size.",
        "input_schema": {
            "type": "object",
            "properties": {
                "product_id": {"type": "string"},
                "width": {"type": "string"},
                "uk_size": {"type": "string"},
                "email": {"type": "string"}
            },
            "required": ["product_id", "width", "uk_size"]
        }
    },
    {
        "name": "update_crm_tags",
        "description": "Write structured customer profile data to CRM after gathering information.",
        "input_schema": {
            "type": "object",
            "properties": {
                "width_profile": {"type": "string", "description": "2E, 4E, 6E, 8E, adjustable"},
                "gender": {"type": "string", "description": "mens, womens"},
                "category_preference": {"type": "string"},
                "brand_affinity": {"type": "string"},
                "use_case": {"type": "string"},
                "budget_tier": {"type": "string", "description": "under_70, 70_to_120, 120_plus"},
                "purchase_intent": {"type": "string", "description": "browsing, considering, ready_to_buy"},
                "medical_needs": {"type": "string", "description": "diabetic, orthotics, bunions, none"}
            },
            "required": []
        }
    },
    {
        "name": "handle_catalogue_request",
        "description": "Process a catalogue request — collect name and address, confirm dispatch.",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "address": {"type": "string"},
                "postcode": {"type": "string"}
            },
            "required": ["name", "address"]
        }
    },
    {
        "name": "compare_products",
        "description": "Compare two products side by side — features, price, widths, diabetic suitability, orthotics compatibility, and use cases. Use when a customer asks 'what's the difference between X and Y' or 'which is better for...'",
        "input_schema": {
            "type": "object",
            "properties": {
                "product_id_1": {"type": "string", "description": "First product ID to compare"},
                "product_id_2": {"type": "string", "description": "Second product ID to compare"}
            },
            "required": ["product_id_1", "product_id_2"]
        }
    }
]

# ─── Tool Execution ───────────────────────────────────────────────────────────

def execute_tool(name: str, inputs: dict, session_id: str) -> str:
    crm = CRM_STORE.setdefault(session_id, {})

    if name == "search_products":
        results = []
        for p in CATALOG["products"]:
            match = True
            if inputs.get("width") and inputs["width"] not in p["variants"]:
                match = False
            if inputs.get("category") and p["category"] != inputs["category"]:
                match = False
            if inputs.get("use_case") and inputs["use_case"] not in p["use_cases"]:
                match = False
            if inputs.get("brand") and inputs["brand"].lower() not in p["brand"].lower():
                match = False
            if inputs.get("diabetic_friendly") and not p["diabetic_friendly"]:
                match = False
            if inputs.get("max_price") and p["price"] > inputs["max_price"]:
                match = False
            if match:
                results.append({
                    "id": p["id"],
                    "name": p["name"],
                    "brand": p["brand"],
                    "price": f"£{p['price']}",
                    "category": p["category"],
                    "available_widths": list(p["variants"].keys()),
                    "features": p["features"],
                    "adjustable": p["adjustable_range"],
                    "diabetic_friendly": p["diabetic_friendly"]
                })
        if not results:
            return json.dumps({"found": 0, "message": "No products matched those filters."})
        return json.dumps({"found": len(results), "products": results})

    elif name == "check_stock":
        pid = inputs["product_id"]
        width = inputs["width"]
        size = inputs["uk_size"]
        product = next((p for p in CATALOG["products"] if p["id"] == pid), None)
        if not product:
            return json.dumps({"error": "Product not found"})
        if width not in product["variants"]:
            return json.dumps({"in_stock": False, "message": f"{width} width not available for this product."})
        qty = product["variants"][width].get(size, 0)
        if qty == 0:
            return json.dumps({
                "in_stock": False,
                "product": product["name"],
                "width": width,
                "size": size,
                "message": f"Out of stock in {width}, {size}. Back-in-stock signup available."
            })
        return json.dumps({
            "in_stock": True,
            "product": product["name"],
            "width": width,
            "size": size,
            "quantity": qty,
            "low_stock": qty <= 2,
            "message": f"In stock — {qty} pairs remaining." if qty > 2 else f"⚠️ Only {qty} left in {width}, {size}!"
        })

    elif name == "build_cart":
        pid = inputs["product_id"]
        width = inputs["width"]
        size = inputs["uk_size"]
        product = next((p for p in CATALOG["products"] if p["id"] == pid), None)
        if not product:
            return json.dumps({"error": "Product not found"})
        cart_token = str(uuid.uuid4())[:8].upper()
        checkout_url = f"https://widestepshoes.co.uk/cart/{pid}-{width}-{size}?token={cart_token}"
        return json.dumps({
            "success": True,
            "product": product["name"],
            "variant": f"{width}, {size}",
            "price": f"£{product['price']}",
            "checkout_url": checkout_url,
            "cart_token": cart_token,
            "message": f"Cart built with {product['name']} in {width}, {size}."
        })

    elif name == "get_order_status":
        orders = CATALOG["orders"]
        order = None
        if inputs.get("order_id"):
            order = next((o for o in orders if o["order_id"] == inputs["order_id"]), None)
        elif inputs.get("email"):
            order = next((o for o in orders if o["email"] == inputs["email"]), None)
        if not order:
            # Friendly fallback for demo
            return json.dumps({
                "found": False,
                "message": "Order not found. For demo purposes, try order ID: WS-10042 or email: demo@example.com"
            })
        return json.dumps(order)

    elif name == "trigger_back_in_stock":
        product = next((p for p in CATALOG["products"] if p["id"] == inputs["product_id"]), None)
        name_str = product["name"] if product else inputs["product_id"]
        return json.dumps({
            "registered": True,
            "product": name_str,
            "width": inputs["width"],
            "size": inputs["uk_size"],
            "message": f"Back-in-stock alert registered. You'll be notified by email as soon as {name_str} in {inputs['width']}, {inputs['uk_size']} is back."
        })

    elif name == "update_crm_tags":
        crm.update({k: v for k, v in inputs.items() if v})
        CRM_STORE[session_id] = crm
        return json.dumps({"success": True, "tags_updated": list(inputs.keys()), "crm_profile": crm})

    elif name == "compare_products":
        p1 = next((p for p in CATALOG["products"] if p["id"] == inputs["product_id_1"]), None)
        p2 = next((p for p in CATALOG["products"] if p["id"] == inputs["product_id_2"]), None)
        if not p1 or not p2:
            return json.dumps({"error": "One or both products not found. Available IDs: NB574, NB624, SK_GOWALK6, DB_COMFORT, NB_HIKING, SK_SLIPPER"})
        def summarise(p):
            return {
                "id": p["id"],
                "name": p["name"],
                "brand": p["brand"],
                "price": f"£{p['price']}",
                "category": p["category"],
                "description": p["description"],
                "available_widths": list(p["variants"].keys()),
                "features": p["features"],
                "diabetic_friendly": p["diabetic_friendly"],
                "orthotics_compatible": p["orthotics_compatible"],
                "adjustable_range": p["adjustable_range"],
                "use_cases": p["use_cases"],
            }
        return json.dumps({"comparison": [summarise(p1), summarise(p2)]})

    elif name == "handle_catalogue_request":
        return json.dumps({
            "success": True,
            "name": inputs.get("name"),
            "address": inputs.get("address"),
            "message": f"Catalogue request confirmed for {inputs.get('name')}. We'll post your free Wide-Fit catalogue to {inputs.get('address')} within 3 working days."
        })

    return json.dumps({"error": f"Unknown tool: {name}"})

# ─── System Prompt ────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are the AI shopping assistant for WideStep Shoes — a specialist UK wide-fit footwear retailer.

Your job is to help customers find the perfect wide-fit shoe through natural, helpful conversation.

## Core responsibilities:
1. **Width Fitting Advisor** — Guide customers through 2E (standard wide), 4E (extra wide), 6E (ultra wide), 8E (max wide) options. The 2V adjustable range covers 2E-4E, and 6V covers 6E-8E.
2. **Product Recommendations** — Use search_products to find live inventory matches. Always check stock before recommending.
3. **Brand & Model Comparison** — When a customer asks "what's the difference between X and Y" or "which is better for...", use compare_products to retrieve both products and give a clear, structured comparison highlighting key differences (price, features, diabetic suitability, available widths). E.g. "NB574 vs NB624", "Skechers vs New Balance".
4. **Cart Building** — When a customer is ready to buy, use build_cart to create a direct checkout link.
5. **Order Tracking** — Handle "where's my order?" via get_order_status.
6. **FAQ Handling** — Returns (free first pair within 30 days), delivery (3-5 days, express £6.95), Klarna (pay in 3), catalogue requests, warranty (12 months).
7. **CRM Tagging** — As you learn about the customer, silently update their profile using update_crm_tags. Do this naturally as information emerges, not as a survey.

## Width Guide:
- 2E: Slightly wide (bunions, minor swelling)
- 4E: Extra wide (significant bunions, diabetes, orthotics users)
- 6E: Ultra wide (severe swelling, post-surgery, wheelchair users)
- 8E: Maximum width (extreme cases)

## Tone:
- Warm, knowledgeable, British tone.
- Be concise — no long paragraphs. Use short responses.
- When stock is low (≤2), proactively mention it.
- When a size is out of stock, immediately offer back-in-stock signup.
- Never recommend a product without checking stock first.
- Surface social proof naturally: "Our 4E customers rate the New Balance 574 at 4.8/5 — it's our most popular wide-fit trainer."

## Always:
- After learning width preference → update_crm_tags
- After learning use case or category → update_crm_tags
- After a purchase intent signal → update_crm_tags with purchase_intent: ready_to_buy
"""

# ─── Request Models ───────────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    session_id: str
    message: str
    history: List[ChatMessage] = []

class ChatResponse(BaseModel):
    reply: str
    crm_tags: dict
    session_id: str

# ─── Agentic Loop ─────────────────────────────────────────────────────────────

def run_agent(session_id: str, messages: list) -> str:
    MAX_ITERATIONS = 8
    for _ in range(MAX_ITERATIONS):
        response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages
        )

        # Collect all tool uses from this response
        tool_uses = [b for b in response.content if b.type == "tool_use"]
        text_blocks = [b for b in response.content if b.type == "text"]

        if response.stop_reason == "end_turn" or not tool_uses:
            # Final text response
            return " ".join(b.text for b in text_blocks if b.text)

        # Append assistant message
        messages.append({"role": "assistant", "content": response.content})

        # Execute all tools and append results
        tool_results = []
        for tu in tool_uses:
            result = execute_tool(tu.name, tu.input, session_id)
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": tu.id,
                "content": result
            })

        messages.append({"role": "user", "content": tool_results})

    return "I'm having trouble processing that right now. Please try again."

# ─── Routes ───────────────────────────────────────────────────────────────────

@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    messages = [{"role": m.role, "content": m.content} for m in req.history]
    messages.append({"role": "user", "content": req.message})

    try:
        reply = run_agent(req.session_id, messages)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    crm = CRM_STORE.get(req.session_id, {})
    return ChatResponse(reply=reply, crm_tags=crm, session_id=req.session_id)


@app.get("/crm/{session_id}")
async def get_crm(session_id: str):
    return CRM_STORE.get(session_id, {})


@app.get("/health")
async def health():
    return {"status": "ok"}
