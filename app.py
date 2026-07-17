"""
Lemon Button Cafe - Ordering System
Flask + SQLite backend.

Run:      python app.py
Customer: http://localhost:5000/
Admin:    http://localhost:5000/admin
"""

from flask import Flask, request, jsonify, render_template_string, Response
import sqlite3
import os
import json
from datetime import datetime

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.environ.get("DB_DIR", APP_DIR)
os.makedirs(DB_DIR, exist_ok=True)
DB_PATH = os.path.join(DB_DIR, "orders.db")

app = Flask(__name__)


# ------------------------------------------------------------
# Database helpers
# ------------------------------------------------------------
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_column(conn, table_name, column_name, column_def):
    cols = [row[1] for row in conn.execute(f"PRAGMA table_info({table_name})").fetchall()]
    if column_name not in cols:
        conn.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_def}")


def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS orders (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name   TEXT    NOT NULL,
            room_number     TEXT,
            phone           TEXT,
            notes           TEXT,
            diet_preference TEXT    DEFAULT '',
            items_json      TEXT    NOT NULL,
            item_count      INTEGER NOT NULL,
            created_at      TEXT    NOT NULL
        )
        """
    )
    ensure_column(conn, "orders", "diet_preference", "TEXT DEFAULT ''")
    conn.commit()
    conn.close()


init_db()


# ------------------------------------------------------------
# Menu data
# ------------------------------------------------------------
MENU = [
    {
        "category": "Tapas",
        "items": [
            {"name": "Prawn Chili Olio", "desc": "Prawn in garlic, chili and olive oil, 3 slices of toasted crispy garlic butter baguette."},
            {"name": "Chef's Special Beef Hor Fun", "desc": "Wok hei flat rice noodles in light oyster sauce with beef slice, vegetables, egg sauce."},
            {"name": "Classic Mushroom", "desc": "Served with toasted garlic bread (2 pcs)."},
            {"name": "Deep Fried Dumpling", "desc": "Chicken dumpling served with Thai chili dipping sauce."},
            {"name": "Panipuri", "desc": "Crispy puris (6 pcs) with tangy tamarind sauce, flavourful potato mix, mixed salad."},
        ],
    },
    {
        "category": "Pot & Wok",
        "items": [
            {"name": "Lemon Button Chicken Curry", "desc": "Cooked with potatoes and tomato. Served with steamed white rice."},
        ],
    },
    {
        "category": "Local Favourite",
        "items": [
            {"name": "Singapore Fried Bee Hoon", "desc": "Meehoon stir-fried with chicken, prawn and egg."},
            {"name": "Lemon Button Mee Goreng Mamak", "desc": "Stir-fried yellow noodles with prawn, chicken, fish cake and beancurd."},
            {"name": "Lemon Button Signature Fried Rice", "desc": "White rice fried with homemade spicy prawn paste, chicken, prawn, fried egg and keropok."},
            {"name": "Wok Fried Koay Teow", "desc": "Flat rice noodles stir-fried with soy sauce, prawn, chicken, fish cake, vegetables and egg."},
            {"name": "Cantonese Fried Rice", "desc": "White rice fried with chicken, prawn, vegetables, fried egg, keropok + chicken wing + steamed rice."},
        ],
    },
    {
        "category": "Sharing Delight",
        "items": [
            {"name": "House Special Wings", "desc": "Chicken wings glazed with honey and special homemade seasoning."},
            {"name": "Cameron Farmer's Market Feast", "desc": "Stir-fried mixed vegetables."},
            {"name": "Homemade Soup", "desc": "Served with 1 pc garlic bread."},
            {"name": "Cajun Potato Wedges", "desc": "Wedges served with cajun mayo."},
            {"name": "Potato Fries", "desc": "Served with mayonnaise dip."},
        ],
    },
    {
        "category": "Salad",
        "items": [
            {"name": "Cameron Special Salad", "desc": "Orange, strawberry, green salad with citrus vinaigrette."},
            {"name": "Cream of Pumpkin", "desc": "Roast pumpkin with oregano, onion, and cream."},
            {"name": "Classic Greek Salad", "desc": "Romaine, tomatoes, cucumbers, olives, capsicum, onions, feta cheese, zesty house dressing."},
            {"name": "Nicoise Salad", "desc": "Romaine, tomatoes, cucumber, olives, boiled potato, boiled egg, french bean and tuna chunk with dressing."},
        ],
    },
    {
        "category": "Kiddo's Menu",
        "items": [
            {"name": "Kiddo Chicken Nugget with Sausage", "desc": "3 pcs nugget, 2 pcs cocktail sausage, sauté mixed vege, cut fruits."},
            {"name": "Kiddo Fish and Chips", "desc": "Crispy battered fried fish with golden fries, tartar sauce, cut fruits."},
            {"name": "Kiddo Spaghetti Bolognese", "desc": "Ground beef in Italian tomato sauce, parmesan, sauté mixed vege, cut fruits."},
            {"name": "Kiddo Meatballs and Mash", "desc": "5 pcs homemade chicken meatballs, mash potato, brown sauce, cut fruits."},
            {"name": "Kiddo Mac and Cheese", "desc": "Mac and cheese, sauté mixed vege, cut fruits."},
        ],
    },
    {
        "category": "Warisan Flavours",
        "items": [
            {"name": "Village-Style Ayam Penyet", "desc": "Smashed fried chicken, white rice, ulam-ulaman, eggplant with sambal hijau, keropok, clear chicken soup."},
            {"name": "Briyani Rice with Ayam Masak Merah", "desc": "Spiced briyani rice, chicken in spicy tomato gravy, pickled vege, papadom, eggplant sambal hijau."},
            {"name": "Briyani Rice with Beef Peratal", "desc": "Spiced briyani rice with slow-cooked beef peratal, pickled vege, papadom, eggplant sambal hijau."},
        ],
    },
    {
        "category": "Slurp & Savour",
        "items": [
            {"name": "Udon Noodle Soup", "desc": "Udon in dashi broth with chicken thigh, white tofu, half-boiled egg, nori, wakame, sesame, spring onions."},
            {"name": "Classic Beef Broth Noodles", "desc": "Vermicelli or yellow noodles with beef tenderloin, beef balls in herb-infused broth with sambal kicap."},
            {"name": "Creamy Thai Tomyum Pasta", "desc": "Spaghetti with prawns and mussels in creamy Tom Yum sauce."},
            {"name": "Sarawak Laksa", "desc": "Vermicelli with prawns, shredded chicken and egg omelette in authentic Sarawak laksa gravy."},
        ],
    },
    {
        "category": "Western Favourites — Mains",
        "items": [
            {"name": "Beef Steak", "desc": "Sirloin steak (200 g), sautéed vegetables, mashed potatoes, black pepper sauce."},
            {"name": "Classic Fish & Chips", "desc": "Crispy battered fried fish, golden fries, coleslaw, lemon slice, tartar sauce."},
            {"name": "Grilled Chicken Chop", "desc": "Butter mixed vegetables, mashed potatoes, black pepper sauce."},
            {"name": "Classic Chicken Roulade", "desc": "Chicken breast, cheddar, spinach, caramelized onion, mixed vege, sautéed potatoes."},
            {"name": "Grill Lamb Rack", "desc": "Lamb rack (250 g), butter mixed vegetables, mashed potatoes, mint sauce."},
        ],
    },
    {
        "category": "Pasta & Pizza",
        "items": [
            {"name": "Spaghetti Beef Bolognese", "desc": "Ground beef in Italian tomato sauce, grated parmesan cheese."},
            {"name": "Spaghetti Prawn Marinara", "desc": "Prawns in Italian marinara sauce, vegetables, oregano."},
            {"name": "Spaghetti Carbonara", "desc": "Fresh mushroom, chicken ham."},
            {"name": "Fisherman Pasta", "desc": "Grilled salmon with prawns and spaghetti aglio olio."},
            {"name": "Tangy Chicken Pizza", "desc": "Sliced chicken, chicken ham, onion, capsicum, pineapple, mozzarella."},
            {"name": "Lemon Button Special Pizza", "desc": "Capsicum, onion, fresh mushroom, mozzarella cheese."},
        ],
    },
    {
        "category": "Burgers",
        "items": [
            {"name": "Lemon Button Beef Burger", "desc": "Beef patty, coleslaw, potato fries."},
            {"name": "Lemon Button Chicken Burger", "desc": "Marinated chicken chop, cheddar cheese, fried egg, coleslaw, potato fries."},
        ],
    },
    {
        "category": "Desserts",
        "items": [
            {"name": "Ice Cream", "desc": "Choice of vanilla, strawberry, chocolate."},
            {"name": "Fresh Fruits Platter", "desc": "Assorted fresh seasonal fruits."},
            {"name": "Chocolate Brownies", "desc": "Chocolate fudge brownie served with vanilla ice cream."},
            {"name": "Homemade Scones (2 pcs)", "desc": "Homemade strawberry jam, butter, fresh whipped cream."},
            {"name": "Cake of the Day", "desc": "Chef's daily selection."},
            {"name": "Waffle with Cream and Strawberry Coulis", "desc": "Classic waffle, homemade strawberry coulis with cream."},
            {"name": "Sago Gula Melaka", "desc": "Sago, gula melaka, coconut milk."},
        ],
    },
    {
        "category": "Signature / Platters",
        "items": [
            {"name": "Steamboat", "desc": "Fresh vegetables, chicken, calamari, prawns, fishballs, crab sticks, 2 noodle types, eggs & fried rice. Choice of Chicken or Tomyam soup."},
        ],
    },
    {
        "category": "Tea",
        "items": [
            {"name": "Honey Flower Tea — Jasmine", "desc": "Honey flower tea."},
            {"name": "Honey Flower Tea — Lavender", "desc": "Honey flower tea."},
            {"name": "Honey Flower Tea — Roselle", "desc": "Honey flower tea."},
            {"name": "Honey Flower Tea — Rose", "desc": "Honey flower tea."},
            {"name": "Honey Flower Tea — Butterfly Pea", "desc": "Honey flower tea."},
            {"name": "Mix Flower Tea", "desc": "Blend of flower teas."},
            {"name": "English Breakfast", "desc": "Specialty tea."},
            {"name": "Earl Grey", "desc": "Specialty tea."},
            {"name": "Green Tea", "desc": "Specialty tea."},
            {"name": "Chamomile", "desc": "Specialty tea."},
            {"name": "Strawberry Tea", "desc": "Specialty tea."},
            {"name": "Lychee Tea", "desc": "Specialty tea."},
            {"name": "Masala Ginger Lemon", "desc": "Local tea."},
            {"name": "Honey Lemon", "desc": "Local tea."},
            {"name": "Teh Tarik", "desc": "Local tea."},
            {"name": "Ice Lemon Tea", "desc": "Local tea."},
        ],
    },
    {
        "category": "Coffee & Chocolate",
        "items": [
            {"name": "Single Espresso", "desc": ""},
            {"name": "Double Espresso", "desc": ""},
            {"name": "Long Black", "desc": ""},
            {"name": "Flat White", "desc": ""},
            {"name": "Cappuccino", "desc": ""},
            {"name": "Caffe Latte", "desc": ""},
            {"name": "Hot Chocolate", "desc": ""},
            {"name": "Nescafe", "desc": ""},
            {"name": "Milo", "desc": ""},
            {"name": "Coffee with Milk", "desc": ""},
            {"name": "Kopi 'O'", "desc": ""},
            {"name": "Chai Latte", "desc": ""},
        ],
    },
    {
        "category": "Fresh Juices",
        "items": [
            {"name": "Carrot Juice", "desc": "Freshly pressed."},
            {"name": "Orange Juice", "desc": "Freshly pressed."},
            {"name": "Watermelon Juice", "desc": "Freshly pressed."},
            {"name": "Mixed Juice (2 Varieties)", "desc": "Please state preference in notes."},
        ],
    },
    {
        "category": "Milkshakes",
        "items": [
            {"name": "Vanilla Milkshake", "desc": ""},
            {"name": "Chocolate Milkshake", "desc": ""},
            {"name": "Strawberry Milkshake", "desc": ""},
            {"name": "Coffee Milkshake", "desc": ""},
            {"name": "Oreo Milkshake", "desc": ""},
        ],
    },
    {
        "category": "Mocktails",
        "items": [
            {"name": "Shirley Temple", "desc": ""},
            {"name": "Fruit Punch", "desc": ""},
            {"name": "Virgin Mojito", "desc": ""},
            {"name": "Orange Mojito", "desc": ""},
            {"name": "Cranberry Mojito", "desc": ""},
        ],
    },
    {
        "category": "Refreshers",
        "items": [
            {"name": "Lychee Mint", "desc": ""},
            {"name": "Ribena Longan", "desc": ""},
            {"name": "Bora Bora", "desc": ""},
            {"name": "Strawberry Delight", "desc": ""},
            {"name": "Mango Tango Lagoon", "desc": ""},
            {"name": "Lemon Button's Lemonade", "desc": ""},
            {"name": "Mango Paplovo", "desc": ""},
        ],
    },
    {
        "category": "Other Beverages",
        "items": [
            {"name": "Mineral Water 500 ml", "desc": "Still mineral water."},
            {"name": "Sparkling Water", "desc": ""},
            {"name": "Coke", "desc": ""},
            {"name": "Coke Zero", "desc": ""},
            {"name": "Sprite", "desc": ""},
            {"name": "A&W Float", "desc": ""},
        ],
    },
]


VEGETARIAN_ITEM_NAMES = {
    "Classic Mushroom",
    "Panipuri",
    "Cameron Farmer's Market Feast",
    "Cajun Potato Wedges",
    "Potato Fries",
    "Cameron Special Salad",
    "Cream of Pumpkin",
    "Classic Greek Salad",
    "Kiddo Mac and Cheese",
    "Lemon Button Special Pizza",
    "Ice Cream",
    "Fresh Fruits Platter",
    "Chocolate Brownies",
    "Homemade Scones (2 pcs)",
    "Cake of the Day",
    "Waffle with Cream and Strawberry Coulis",
    "Sago Gula Melaka",
}

DRINK_CATEGORIES = {
    "Tea",
    "Coffee & Chocolate",
    "Fresh Juices",
    "Milkshakes",
    "Mocktails",
    "Refreshers",
    "Other Beverages",
}

BOTH_CATEGORIES = set()


def build_menu_with_diet(menu):
    enhanced = []
    for category_block in menu:
        category_name = category_block["category"]
        enhanced_items = []
        for item in category_block["items"]:
            diet = "non_vege"
            if category_name in BOTH_CATEGORIES:
                diet = "both"
            elif item["name"] in VEGETARIAN_ITEM_NAMES:
                diet = "vege"
            enhanced_items.append({**item, "diet": diet})
        enhanced.append({"category": category_name, "items": enhanced_items})
    return enhanced


MENU_WITH_DIET = build_menu_with_diet(MENU)
FOOD_ONLY_MENU_WITH_DIET = [block for block in MENU_WITH_DIET if block["category"] not in DRINK_CATEGORIES]


def diet_label(value):
    return {
        "vege": "Vege",
        "non_vege": "Non-Vege",
        "both": "Both",
        "": "-",
        None: "-",
    }.get(value, str(value))


def parse_order_items(items_json):
    try:
        data = json.loads(items_json or "[]")
        return data if isinstance(data, list) else []
    except Exception:
        return []


# ------------------------------------------------------------
# Templates
# ------------------------------------------------------------
CUSTOMER_HTML = r"""
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>Lemon Button Cafe — Order Menu</title>
<style>
 :root{
   --lemon:#f7d94c; --lemon-dk:#d4b400; --ink:#2b2b2b;
   --paper:#fffdf5; --line:#efe6b8; --accent:#3f7d43;
   --soft:#f7f4e5;
 }
 *{box-sizing:border-box}
 body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;
      background:var(--paper);color:var(--ink);line-height:1.5}
 header{background:linear-gradient(135deg,var(--lemon),var(--lemon-dk));
        padding:28px 20px;text-align:center;box-shadow:0 2px 6px rgba(0,0,0,.08)}
 header h1{margin:0;font-size:2rem;letter-spacing:1px}
 header p{margin:6px 0 0;font-size:.95rem;opacity:.8}
 .wrap{max-width:920px;margin:0 auto;padding:24px 18px 120px}
 .card{background:#fff;border:1px solid var(--line);border-radius:12px;
       padding:20px;margin-bottom:22px;box-shadow:0 1px 3px rgba(0,0,0,.04)}
 .card h2{margin:0 0 10px;font-size:1.15rem;color:var(--accent);
         border-bottom:2px dashed var(--lemon);padding-bottom:6px}
 label.field{display:block;margin-bottom:12px;font-weight:600;font-size:.9rem}
 label.field input,label.field textarea{width:100%;padding:10px 12px;font-size:1rem;
   border:1px solid #ddd;border-radius:8px;font-family:inherit;margin-top:4px}
 label.field textarea{min-height:70px;resize:vertical}
 .diet-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin-top:10px}
 .diet-choice input{display:none}
 .diet-choice label{display:block;padding:16px;border:2px solid #e4e4e4;border-radius:12px;background:#fff;cursor:pointer}
 .diet-choice label strong{display:block;font-size:1rem;margin-bottom:4px}
 .diet-choice label span{font-size:.85rem;color:#666}
 .diet-choice input:checked + label{border-color:var(--accent);background:#eef8ef;box-shadow:0 0 0 3px rgba(63,125,67,.12)}
 .hint{font-size:.9rem;color:#666;margin-top:8px}
 .menu-card{display:none}
 .menu-card.active{display:block}
 .cat{margin-bottom:22px}
 .cat h3{margin:0 0 8px;font-size:1.05rem;color:var(--ink);
         background:var(--lemon);padding:8px 12px;border-radius:8px;display:inline-block}
 .item{display:flex;align-items:flex-start;gap:10px;padding:10px 6px;border-bottom:1px dotted #eadb6d}
 .item:last-child{border-bottom:none}
 .item input[type=checkbox]{margin-top:4px;transform:scale(1.25);accent-color:var(--accent);cursor:pointer}
 .item label{flex:1;cursor:pointer}
 .item .name{font-weight:600}
 .item .desc{font-size:.85rem;color:#666;margin-top:2px}
 .tag{display:inline-block;margin-left:8px;padding:2px 8px;border-radius:999px;font-size:.72rem;background:var(--soft);color:#666}
 .qty{width:56px;padding:4px 6px;border:1px solid #ccc;border-radius:6px;font-size:.9rem;text-align:center}
 .submit-bar{position:fixed;bottom:0;left:0;right:0;background:#fff;
             border-top:1px solid var(--line);padding:12px 18px;
             display:flex;align-items:center;gap:12px;justify-content:space-between;
             box-shadow:0 -2px 8px rgba(0,0,0,.06)}
 .count{font-weight:600}
 button.primary{background:var(--accent);color:#fff;border:0;padding:12px 24px;
                border-radius:10px;font-size:1rem;font-weight:600;cursor:pointer}
 button.primary:disabled{opacity:.5;cursor:not-allowed}
 .banner{background:#e7f6e8;border:1px solid #b7dfba;color:#245c28;padding:14px;border-radius:10px;margin-bottom:18px;display:none}
 .menu-filter-note{margin-top:0;font-size:.92rem;color:#666}
 @media (max-width:640px){
   .submit-bar{flex-direction:column;align-items:stretch}
   button.primary{width:100%}
 }
</style>
</head>
<body>
<header>
  <h1>🍋 Lemon Button Cafe</h1>
  <p>Hotel De'La Ferns • Cameron Highlands</p>
</header>

<form id="orderForm" class="wrap" onsubmit="return submitOrder(event)">
  <div id="successBanner" class="banner"></div>

  <div class="card">
    <h2>Your Details</h2>
    <label class="field">Name *
      <input type="text" name="customer_name" required maxlength="80" placeholder="Full name" />
    </label>
    <label class="field">Allergies
      <textarea name="notes" placeholder="Allergies, no peanuts, no dairy, etc."></textarea>
    </label>
  </div>

  <div class="card">
    <h2>Meal Preference</h2>
    <div class="diet-grid">
      <div class="diet-choice">
        <input type="radio" id="diet_vege" name="diet_preference" value="vege" onchange="applyDietFilter()" />
        <label for="diet_vege">
          <strong>Vege</strong>
          <span>Show vegetarian food only</span>
        </label>
      </div>
      <div class="diet-choice">
        <input type="radio" id="diet_non_vege" name="diet_preference" value="non_vege" onchange="applyDietFilter()" />
        <label for="diet_non_vege">
          <strong>Non-Vege</strong>
          <span>Show non-vegetarian food only</span>
        </label>
      </div>
    </div>
    <div class="hint">Please choose Vege or Non-Vege first. The menu will appear after selection.</div>
  </div>

  <div class="card menu-card" id="menuCard">
    <h2>Choose Your Meals</h2>
    <p class="menu-filter-note" id="menuFilterNote">Tick the items you would like to order. Adjust quantity if needed.</p>
    {% for cat in menu %}
      <div class="cat menu-category">
        <h3>{{ cat.category }}</h3>
        {% for item in cat['items'] %}
          <div class="item menu-item" data-diet="{{ item.diet }}">
            <input type="checkbox"
                   id="chk_{{ cat.category|replace(' ','_')|replace('&','and') }}_{{ loop.index0 }}"
                   class="menu-check"
                   data-category="{{ cat.category }}"
                   data-name="{{ item.name }}"
                   data-diet="{{ item.diet }}"
                   onchange="updateCount()" />
            <label for="chk_{{ cat.category|replace(' ','_')|replace('&','and') }}_{{ loop.index0 }}">
              <div class="name">{{ item.name }}
                {% if item.diet == 'vege' %}<span class="tag">Vege</span>{% elif item.diet == 'non_vege' %}<span class="tag">Non-Vege</span>{% endif %}
              </div>
              {% if item.desc %}<div class="desc">{{ item.desc }}</div>{% endif %}
            </label>
            <input type="number" class="qty" min="1" max="20" value="1" title="Quantity" />
          </div>
        {% endfor %}
      </div>
    {% endfor %}
  </div>

  <div class="submit-bar">
    <span class="count">Selected: <span id="cnt">0</span> item(s)</span>
    <button type="submit" class="primary" id="submitBtn" disabled>Place Order</button>
  </div>
</form>

<script>
function getSelectedDiet(){
  const selected = document.querySelector('input[name="diet_preference"]:checked');
  return selected ? selected.value : '';
}

function updateCount(){
  const selectedDiet = getSelectedDiet();
  const n = document.querySelectorAll('.menu-check:checked').length;
  document.getElementById('cnt').textContent = n;
  document.getElementById('submitBtn').disabled = (!selectedDiet || n === 0);
}

function applyDietFilter(){
  const selectedDiet = getSelectedDiet();
  const menuCard = document.getElementById('menuCard');
  const note = document.getElementById('menuFilterNote');

  if(!selectedDiet){
    menuCard.classList.remove('active');
    document.querySelectorAll('.menu-check').forEach(chk => { chk.checked = false; chk.disabled = true; });
    document.querySelectorAll('.menu-item').forEach(item => item.style.display = 'none');
    updateCount();
    return;
  }

  menuCard.classList.add('active');
  note.textContent = selectedDiet === 'vege'
    ? 'Showing vegetarian food only.'
    : 'Showing non-vegetarian food only.';

  document.querySelectorAll('.menu-item').forEach(item => {
    const diet = item.dataset.diet;
    const allowed = (selectedDiet === 'vege')
      ? (diet === 'vege' || diet === 'both')
      : (diet === 'non_vege' || diet === 'both');

    item.style.display = allowed ? 'flex' : 'none';
    const checkbox = item.querySelector('.menu-check');
    checkbox.disabled = !allowed;
    if(!allowed){
      checkbox.checked = false;
      item.querySelector('.qty').value = 1;
    }
  });

  document.querySelectorAll('.menu-category').forEach(cat => {
    const visibleItems = [...cat.querySelectorAll('.menu-item')].filter(el => el.style.display !== 'none');
    cat.style.display = visibleItems.length ? 'block' : 'none';
  });

  updateCount();
}

async function submitOrder(ev){
  ev.preventDefault();
  const form = ev.target;
  const dietPreference = getSelectedDiet();
  if(!dietPreference){
    alert('Please select Vege or Non-Vege first.');
    return false;
  }

  const items = [];
  document.querySelectorAll('.menu-check:checked').forEach(chk => {
    const qty = chk.parentElement.querySelector('.qty').value || 1;
    items.push({
      category: chk.dataset.category,
      name: chk.dataset.name,
      quantity: parseInt(qty, 10)
    });
  });

  if(items.length === 0){
    alert('Please select at least one item.');
    return false;
  }

  const payload = {
    customer_name: form.customer_name.value.trim(),
    notes: form.notes.value.trim(),
    diet_preference: dietPreference,
    items: items
  };

  const btn = document.getElementById('submitBtn');
  btn.disabled = true;
  btn.textContent = 'Placing...';

  try{
    const res = await fetch('/api/orders', {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if(!res.ok) throw new Error(data.error || 'Failed');

    const banner = document.getElementById('successBanner');
    banner.style.display = 'block';
    banner.innerHTML = '✅ Thank you, <b>' + payload.customer_name + '</b>! Your order #' + data.order_id + ' has been received.';

    form.reset();
    document.querySelectorAll('.menu-check').forEach(c => { c.checked = false; c.disabled = true; });
    document.querySelectorAll('.qty').forEach(q => q.value = 1);
    document.querySelectorAll('.menu-item').forEach(item => item.style.display = 'none');
    document.querySelectorAll('.menu-category').forEach(cat => cat.style.display = 'block');
    document.getElementById('menuCard').classList.remove('active');
    updateCount();
    window.scrollTo({top:0,behavior:'smooth'});
  }catch(err){
    alert('Error placing order: ' + err.message);
  }finally{
    btn.textContent = 'Place Order';
    updateCount();
  }
  return false;
}

applyDietFilter();
</script>
</body>
</html>
"""


ADMIN_HTML = r"""
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>Admin — Lemon Button Cafe Orders</title>
<style>
 body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;background:#f5f5f5;color:#222}
 header{background:#2b2b2b;color:#f7d94c;padding:18px 22px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px}
 header h1{margin:0;font-size:1.25rem}
 header a{color:#f7d94c;text-decoration:none;font-size:.9rem;margin-left:14px}
 .wrap{max-width:1280px;margin:0 auto;padding:20px}
 .stats{display:flex;gap:14px;margin-bottom:16px;flex-wrap:wrap}
 .stat{background:#fff;padding:14px 18px;border-radius:10px;box-shadow:0 1px 3px rgba(0,0,0,.06);min-width:130px}
 .stat .lbl{font-size:.75rem;color:#888;text-transform:uppercase;letter-spacing:1px}
 .stat .val{font-size:1.6rem;font-weight:700;color:#3f7d43;margin-top:2px}
 table{width:100%;background:#fff;border-collapse:collapse;border-radius:10px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,.06)}
 th,td{padding:10px 12px;text-align:left;border-bottom:1px solid #eee;font-size:.9rem;vertical-align:top}
 th{background:#f7d94c;color:#2b2b2b;font-weight:700;font-size:.8rem;text-transform:uppercase;letter-spacing:.5px}
 tr:hover{background:#fffdf0}
 .items-list{margin:0;padding-left:18px}
 .items-list li{margin:2px 0}
 .empty{text-align:center;padding:40px;color:#888}
 .badge{display:inline-block;background:#3f7d43;color:#fff;padding:2px 8px;border-radius:10px;font-size:.75rem;font-weight:600}
 .diet-pill{display:inline-block;padding:3px 10px;border-radius:999px;font-size:.75rem;font-weight:700;background:#eef8ef;color:#2c6b31}
 @media (max-width:900px){
   .wrap{padding:12px}
   table{display:block;overflow-x:auto;white-space:nowrap}
 }
</style>
</head>
<body>
<header>
  <h1>🍋 Lemon Button Cafe — Orders Dashboard</h1>
  <div>
    <a href="/">← Customer Menu</a>
    <a href="/api/orders.json" target="_blank">JSON Export</a>
    <a href="/api/orders.csv">CSV Export</a>
  </div>
</header>

<div class="wrap">
  <div class="stats">
    <div class="stat"><div class="lbl">Total Orders</div><div class="val">{{ total_orders }}</div></div>
    <div class="stat"><div class="lbl">Total Items Ordered</div><div class="val">{{ total_items }}</div></div>
    <div class="stat"><div class="lbl">Unique Customers</div><div class="val">{{ unique_customers }}</div></div>
    <div class="stat"><div class="lbl">Today's Orders</div><div class="val">{{ today_orders }}</div></div>
  </div>

  {% if orders %}
  <table>
    <thead>
      <tr>
        <th>#</th>
        <th>Time</th>
        <th>Customer</th>
        <th>Diet</th>
        <th>Items Ordered</th>
        <th>Qty</th>
        <th>Allergies</th>
      </tr>
    </thead>
    <tbody>
      {% for o in orders %}
      <tr>
        <td><b>#{{ o.id }}</b></td>
        <td>{{ o.created_at }}</td>
        <td>{{ o.customer_name }}</td>
        <td><span class="diet-pill">{{ o.diet_preference_label }}</span></td>
        <td>
          <ul class="items-list">
            {% for it in o.order_items %}
              <li><b>{{ it.name }}</b>{% if it.quantity and it.quantity > 1 %} × {{ it.quantity }}{% endif %}
                <span style="color:#888;font-size:.8rem">({{ it.category }})</span></li>
            {% endfor %}
          </ul>
        </td>
        <td><span class="badge">{{ o.item_count }}</span></td>
        <td style="max-width:220px;white-space:normal">{{ o.notes or '' }}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
  {% else %}
    <div class="empty">No orders yet. Waiting for customers…</div>
  {% endif %}
</div>
</body>
</html>
"""


# ------------------------------------------------------------
# Routes
# ------------------------------------------------------------
@app.route("/")
def home():
    return render_template_string(CUSTOMER_HTML, menu=FOOD_ONLY_MENU_WITH_DIET)


@app.route("/api/orders", methods=["POST"])
def create_order():
    data = request.get_json(force=True, silent=True) or {}
    name = (data.get("customer_name") or "").strip()
    notes = (data.get("notes") or "").strip()[:500]
    diet_preference = (data.get("diet_preference") or "").strip()
    items = data.get("items") or []

    if not name:
        return jsonify({"error": "Customer name is required."}), 400
    if diet_preference not in {"vege", "non_vege"}:
        return jsonify({"error": "Please select Vege or Non-Vege."}), 400
    if not items:
        return jsonify({"error": "At least one item is required."}), 400

    clean_items = []
    for it in items:
        try:
            qty = max(1, min(20, int(it.get("quantity") or 1)))
        except Exception:
            qty = 1
        clean_items.append({
            "category": str(it.get("category", ""))[:80],
            "name": str(it.get("name", ""))[:120],
            "quantity": qty,
        })

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO orders(customer_name, room_number, phone, notes, diet_preference, items_json, item_count, created_at)
        VALUES(?,?,?,?,?,?,?,?)
        """,
        (
            name,
            "",
            "",
            notes,
            diet_preference,
            json.dumps(clean_items, ensure_ascii=False),
            sum(i["quantity"] for i in clean_items),
            datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
        ),
    )
    conn.commit()
    order_id = cur.lastrowid
    conn.close()
    return jsonify({"ok": True, "order_id": order_id})


@app.route("/admin")
def admin():
    conn = get_db()
    rows = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    conn.close()

    orders = []
    for r in rows:
        orders.append({
            "id": r["id"],
            "customer_name": r["customer_name"],
            "notes": r["notes"],
            "diet_preference": r["diet_preference"] if "diet_preference" in r.keys() else "",
            "diet_preference_label": diet_label(r["diet_preference"] if "diet_preference" in r.keys() else ""),
            "item_count": r["item_count"],
            "created_at": r["created_at"],
            "order_items": parse_order_items(r["items_json"]),
        })

    today = datetime.utcnow().strftime("%Y-%m-%d")
    stats = {
        "total_orders": len(orders),
        "total_items": sum(o["item_count"] for o in orders),
        "unique_customers": len({o["customer_name"].lower() for o in orders}) if orders else 0,
        "today_orders": sum(1 for o in orders if o["created_at"].startswith(today)),
    }
    return render_template_string(ADMIN_HTML, orders=orders, **stats)


@app.route("/api/orders.json")
def orders_json():
    conn = get_db()
    rows = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    conn.close()
    payload = []
    for r in rows:
        payload.append({
            "id": r["id"],
            "customer_name": r["customer_name"],
            "allergies": r["notes"],
            "diet_preference": r["diet_preference"] if "diet_preference" in r.keys() else "",
            "item_count": r["item_count"],
            "created_at": r["created_at"],
            "items": parse_order_items(r["items_json"]),
        })
    return jsonify(payload)


@app.route("/api/orders.csv")
def orders_csv():
    import csv
    import io

    conn = get_db()
    rows = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    conn.close()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Order ID", "Time", "Customer", "Diet", "Item Count", "Items", "Allergies"])
    for r in rows:
        items = parse_order_items(r["items_json"])
        items_str = "; ".join(f"{i.get('name','')} x{i.get('quantity',1)} ({i.get('category','')})" for i in items)
        writer.writerow([
            r["id"],
            r["created_at"],
            r["customer_name"],
            diet_label(r["diet_preference"] if "diet_preference" in r.keys() else ""),
            r["item_count"],
            items_str,
            r["notes"] or "",
        ])

    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=lemon_button_orders.csv"},
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print("Lemon Button Cafe running:")
    print(f"  Customer menu : http://localhost:{port}/")
    print(f"  Admin view    : http://localhost:{port}/admin")
    app.run(host="0.0.0.0", port=port, debug=False)
