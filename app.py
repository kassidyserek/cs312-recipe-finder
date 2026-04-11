import streamlit as st
import requests
import json
import os
from pathlib import Path

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Recipe Finder 🍽️",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ──────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700&family=DM+Sans:wght@400;500&display=swap');

html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
h1, h2, h3 { font-family: 'Playfair Display', serif; }

.hero {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    border-radius: 20px; padding: 2.5rem 2rem; margin-bottom: 2rem;
    text-align: center; color: #fff; box-shadow: 0 8px 32px rgba(0,0,0,0.3);
}
.hero h1 { font-size: 2.8rem; margin: 0; letter-spacing: -1px; color: #f0c040; }
.hero p  { font-size: 1.05rem; opacity: 0.8; margin-top: 0.4rem; }

.recipe-card {
    background: #fff; border-radius: 16px; overflow: hidden;
    box-shadow: 0 4px 20px rgba(0,0,0,0.10);
    transition: transform 0.18s ease, box-shadow 0.18s ease;
    border: 1px solid #eee; height: 100%;
}
.recipe-card:hover { transform: translateY(-4px); box-shadow: 0 12px 32px rgba(0,0,0,0.16); }
.recipe-card img { width: 100%; height: 180px; object-fit: cover; }
.card-body { padding: 1rem; }
.card-title { font-family: 'Playfair Display', serif; font-size: 1.05rem;
              font-weight: 700; margin: 0 0 0.4rem; color: #1a1a2e; }
.badge { display: inline-block; background: #f0c040; color: #1a1a2e;
         font-size: 0.72rem; font-weight: 700; padding: 2px 8px;
         border-radius: 20px; margin-right: 4px; margin-bottom: 4px; }
.badge-green { background: #d4edda; color: #155724; }
.match-bar-bg  { background: #eee; border-radius: 8px; height: 8px; margin: 6px 0; }
.match-bar-fill { height: 8px; border-radius: 8px;
                  background: linear-gradient(90deg, #f0c040, #e67e22); }

/* Nutrition bars */
.nut-row { display:flex; align-items:center; gap:8px; margin:5px 0; font-size:0.83rem; }
.nut-label { width:72px; font-weight:600; color:#333; }
.nut-bar-bg { flex:1; background:#e8e8e8; border-radius:6px; height:11px; }
.nut-bar-cal  { height:11px; border-radius:6px; background:#e74c3c; }
.nut-bar-prot { height:11px; border-radius:6px; background:#27ae60; }
.nut-bar-carb { height:11px; border-radius:6px; background:#3498db; }
.nut-bar-fat  { height:11px; border-radius:6px; background:#f39c12; }
.nut-val { width:56px; text-align:right; color:#333; font-weight:500; font-size:0.8rem; }

/* Detail panel */
.detail-panel { background:#fafafa; border:1px solid #e0e0e0; border-radius:16px;
                padding:1.2rem; margin-top:0.5rem; color:#111 !important; }
.step-item { display:flex; gap:0.8rem; align-items:flex-start;
             padding:0.5rem 0; border-bottom:1px solid #e0e0e0; color:#111 !important; }
.step-item div { color:#111 !important; }
.step-num { background:#1a1a2e; color:#f0c040; border-radius:50%; width:24px; height:24px;
            display:flex; align-items:center; justify-content:center;
            font-size:0.75rem; font-weight:700; flex-shrink:0; }

/* Meal planner */
.day-card { background:#fff; border-radius:14px; border:2px solid #e8e8e8;
            padding:0.8rem; min-height:140px; transition:border-color 0.2s; }
.day-card:hover { border-color:#f0c040; }
.day-label { font-family:'Playfair Display',serif; font-weight:700; color:#1a1a2e;
             font-size:0.95rem; margin-bottom:6px; border-bottom:2px solid #f0c040; padding-bottom:4px; }
.plan-recipe { background:#f0f4ff; border-radius:8px; padding:4px 7px; margin:3px 0;
               font-size:0.76rem; color:#1a1a2e; }

.section-header { font-family:'Playfair Display',serif; font-size:1.4rem; color:#1a1a2e;
                  border-bottom:3px solid #f0c040; padding-bottom:0.3rem; margin:1.5rem 0 1rem; }
</style>
""", unsafe_allow_html=True)

# ── Constants ──────────────────────────────────────────────────────────────────
SPOONACULAR_BASE = "https://api.spoonacular.com"
FAVORITES_FILE   = Path("favorites.json")
MEAL_PLAN_FILE   = Path("meal_plan.json")
DAYS  = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
MEALS = ["Breakfast","Lunch","Dinner"]

# ── File helpers ───────────────────────────────────────────────────────────────
def get_api_key():
    try:
        return st.secrets["SPOONACULAR_API_KEY"]
    except Exception:
        return os.environ.get("SPOONACULAR_API_KEY", "")

def load_favorites():
    if FAVORITES_FILE.exists():
        with open(FAVORITES_FILE) as f:
            return json.load(f)
    return {}

def save_favorites(favs):
    with open(FAVORITES_FILE, "w") as f:
        json.dump(favs, f, indent=2)

def load_meal_plan():
    if MEAL_PLAN_FILE.exists():
        with open(MEAL_PLAN_FILE) as f:
            return json.load(f)
    return {day: {meal: None for meal in MEALS} for day in DAYS}

def save_meal_plan(plan):
    with open(MEAL_PLAN_FILE, "w") as f:
        json.dump(plan, f, indent=2)

# ── API helpers ────────────────────────────────────────────────────────────────
def search_by_ingredients(api_key, ingredients, exclude, diet, number=12):
    params = {"apiKey": api_key, "ingredients": ",".join(ingredients),
              "number": number, "ranking": 1, "ignorePantry": True}
    r = requests.get(f"{SPOONACULAR_BASE}/recipes/findByIngredients", params=params, timeout=10)
    r.raise_for_status()
    results = r.json()
    filtered = []
    for recipe in results:
        used   = [i["name"].lower() for i in recipe.get("usedIngredients", [])]
        missed = [i["name"].lower() for i in recipe.get("missedIngredients", [])]
        all_names = used + missed
        if any(ex.strip().lower() in " ".join(all_names) for ex in exclude if ex.strip()):
            continue
        filtered.append(recipe)
    for recipe in filtered:
        total = recipe.get("usedIngredientCount", 0) + recipe.get("missedIngredientCount", 0)
        recipe["_match_pct"] = int(recipe.get("usedIngredientCount", 0) / max(total, 1) * 100)
    filtered.sort(key=lambda r: r["_match_pct"], reverse=True)
    return filtered

def get_recipe_info(api_key, recipe_id, nutrition=True):
    params = {"apiKey": api_key, "includeNutrition": nutrition}
    r = requests.get(f"{SPOONACULAR_BASE}/recipes/{recipe_id}/information",
                     params=params, timeout=10)
    r.raise_for_status()
    return r.json()

def extract_nutrition(info):
    nutrients = info.get("nutrition", {}).get("nutrients", [])
    result = {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}
    mapping = {"Calories":"calories","Protein":"protein","Carbohydrates":"carbs","Fat":"fat"}
    for n in nutrients:
        key = mapping.get(n.get("name",""))
        if key:
            result[key] = round(n.get("amount", 0))
    return result

def nutrition_bar(label, value, max_val, bar_class, unit):
    pct = min(int(value / max(max_val, 1) * 100), 100)
    return f"""<div class="nut-row">
        <div class="nut-label">{label}</div>
        <div class="nut-bar-bg"><div class="{bar_class}" style="width:{pct}%;"></div></div>
        <div class="nut-val">{value}{unit}</div>
    </div>"""

# ── Card renderer ──────────────────────────────────────────────────────────────
def render_recipe_card(recipe, favorites, meal_plan, col):
    rid    = recipe["id"]
    title  = recipe["title"]
    image  = recipe.get("image", "")
    match  = recipe.get("_match_pct", 0)
    is_fav = str(rid) in favorites

    with col:
        match_color = "#27ae60" if match >= 70 else "#e67e22" if match >= 40 else "#e74c3c"
        st.markdown(f"""
        <div class="recipe-card">
            {'<img src="' + image + '" alt="' + title + '">' if image else
             '<div style="height:180px;background:#f0f0f0;display:flex;align-items:center;'
             'justify-content:center;font-size:3rem;">🍽️</div>'}
            <div class="card-body">
                <div class="card-title">{title}</div>
                <div style="margin:4px 0 6px;">
                    <span class="badge">Match</span>
                    <span style="font-weight:700;color:{match_color};">{match}%</span>
                </div>
                <div class="match-bar-bg">
                    <div class="match-bar-fill" style="width:{match}%;"></div>
                </div>
                <div style="margin-top:6px;font-size:0.8rem;color:#555;">
                    ✅ {recipe.get('usedIngredientCount',0)} used &nbsp;
                    ❌ {recipe.get('missedIngredientCount',0)} missing
                </div>
            </div>
        </div>""", unsafe_allow_html=True)

        b1, b2 = st.columns(2)
        with b1:
            if st.button("📋 Details", key=f"details_{rid}"):
                st.session_state["selected_recipe"] = rid
        with b2:
            fav_label = "⭐ Saved" if is_fav else "☆ Save"
            if st.button(fav_label, key=f"fav_{rid}"):
                if is_fav:
                    del favorites[str(rid)]
                else:
                    favorites[str(rid)] = {"title": title, "image": image, "id": rid}
                save_favorites(favorites)
                st.rerun()

        with st.expander("📅 Add to Meal Plan"):
            day_pick  = st.selectbox("Day",  DAYS,  key=f"day_{rid}")
            meal_pick = st.selectbox("Meal", MEALS, key=f"meal_{rid}")
            if st.button("➕ Add", key=f"addplan_{rid}"):
                meal_plan[day_pick][meal_pick] = {"id": rid, "title": title, "image": image}
                save_meal_plan(meal_plan)
                st.success(f"Added to {day_pick} {meal_pick}!")
                st.rerun()

# ── Detail renderer ────────────────────────────────────────────────────────────
def render_recipe_details(api_key, recipe_id):
    with st.spinner("Loading recipe details…"):
        info = get_recipe_info(api_key, recipe_id, nutrition=True)

    title        = info.get("title", "")
    image        = info.get("image", "")
    source_url   = info.get("sourceUrl", "#")
    ready_in     = info.get("readyInMinutes", "?")
    servings     = info.get("servings", "?")
    diets        = info.get("diets", [])
    ingredients  = info.get("extendedIngredients", [])
    instructions = info.get("analyzedInstructions", [])
    nut          = extract_nutrition(info)

    st.markdown(f'<div class="section-header">📖 {title}</div>', unsafe_allow_html=True)
    left, right = st.columns([1, 2])

    with left:
        if image:
            st.image(image, use_container_width=True)
        st.markdown(f"⏱ **{ready_in} min** &nbsp; 🍽 **{servings} servings**",
                    unsafe_allow_html=True)
        if diets:
            st.markdown(" ".join(f'<span class="badge badge-green">{d}</span>' for d in diets),
                        unsafe_allow_html=True)
        st.markdown(f"[🔗 Full recipe source]({source_url})")

        # Nutrition
        st.markdown("**📊 Nutrition per serving**")
        bars = (
            nutrition_bar("Calories", nut["calories"], 800,  "nut-bar-cal",  " kcal") +
            nutrition_bar("Protein",  nut["protein"],  60,   "nut-bar-prot", "g") +
            nutrition_bar("Carbs",    nut["carbs"],    100,  "nut-bar-carb", "g") +
            nutrition_bar("Fat",      nut["fat"],      60,   "nut-bar-fat",  "g")
        )
        st.markdown(f'<div class="detail-panel" style="padding:0.8rem;">{bars}</div>',
                    unsafe_allow_html=True)

    with right:
        st.markdown("**Ingredients**")
        if ingredients:
            st.markdown("\n".join(f"- {i['original']}" for i in ingredients))
        else:
            st.info("No ingredient list available.")

        st.markdown("**Instructions**")
        if instructions and instructions[0].get("steps"):
            steps_html = "".join(
                f'<div class="step-item"><div class="step-num">{s["number"]}</div>'
                f'<div>{s["step"]}</div></div>'
                for s in instructions[0]["steps"]
            )
            st.markdown(f'<div class="detail-panel">{steps_html}</div>', unsafe_allow_html=True)
        else:
            st.info("No step-by-step instructions — visit the source link above.")

# ── Meal planner renderer ──────────────────────────────────────────────────────
def render_meal_planner(api_key, meal_plan):
    st.markdown('<div class="section-header">📅 Weekly Meal Planner</div>',
                unsafe_allow_html=True)
    st.caption("Add recipes from the Recipe Finder tab using the '📅 Add to Meal Plan' button on each card.")

    cols = st.columns(7)
    for i, day in enumerate(DAYS):
        with cols[i]:
            day_html = f'<div class="day-card"><div class="day-label">{day[:3]}</div>'
            for meal in MEALS:
                entry = meal_plan[day].get(meal)
                if entry:
                    short = entry['title'][:16] + "…" if len(entry['title']) > 16 else entry['title']
                    day_html += f'<div class="plan-recipe">🍴 {meal[0]} · {short}</div>'
                else:
                    day_html += f'<div style="font-size:0.72rem;color:#bbb;padding:2px 0;">{meal[0]} · —</div>'
            day_html += "</div>"
            st.markdown(day_html, unsafe_allow_html=True)

            for meal in MEALS:
                if meal_plan[day].get(meal):
                    if st.button(f"🗑 {meal[:3]}", key=f"rm_{day}_{meal}"):
                        meal_plan[day][meal] = None
                        save_meal_plan(meal_plan)
                        st.rerun()

    # Shopping list
    st.markdown('<div class="section-header">🛒 Auto Shopping List</div>', unsafe_allow_html=True)
    st.caption("All ingredients needed for your planned meals — perfect for the grocery store.")

    planned = [(v["title"], v["id"])
               for day in DAYS for meal in MEALS
               if (v := meal_plan[day].get(meal))]

    if not planned:
        st.info("Add some recipes to your meal plan to see the shopping list here.")
        return
    if not api_key:
        st.warning("Enter your API key in the sidebar to generate the shopping list.")
        return

    shopping = {}
    with st.spinner("Building shopping list…"):
        seen = set()
        for title, rid in planned:
            if rid in seen:
                continue
            seen.add(rid)
            try:
                info = get_recipe_info(api_key, rid, nutrition=False)
                for ing in info.get("extendedIngredients", []):
                    name = ing.get("name", "").strip().lower()
                    if name:
                        shopping.setdefault(name, set()).add(title)
            except Exception:
                pass

    if shopping:
        items = sorted(shopping.keys())
        c1, c2, c3 = st.columns(3)
        third = len(items) // 3 + 1
        for idx, col in enumerate([c1, c2, c3]):
            with col:
                for item in items[idx*third:(idx+1)*third]:
                    recipes_using = ", ".join(shopping[item])
                    st.markdown(f"- **{item.capitalize()}**  \n  *{recipes_using}*")
    else:
        st.info("Could not retrieve ingredients for planned recipes.")

# ── Session state ──────────────────────────────────────────────────────────────
if "selected_recipe" not in st.session_state:
    st.session_state["selected_recipe"] = None
if "search_results" not in st.session_state:
    st.session_state["search_results"] = []

# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
    <h1>🍽️ Recipe Finder</h1>
    <p>Find recipes by ingredients · nutrition info · weekly meal planner · favorites</p>
</div>
""", unsafe_allow_html=True)

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Settings")
    api_key = st.text_input("🔑 Spoonacular API Key",
                             value=get_api_key(), type="password",
                             help="Get a free key at spoonacular.com")
    st.markdown("---")
    diet_options = ["None","vegetarian","vegan","gluten free","ketogenic","paleo","dairy free"]
    diet = st.selectbox("🥗 Dietary Restriction", diet_options)
    max_results = st.slider("🔢 Max Results", 4, 20, 12, step=4)
    st.markdown("---")
    st.markdown("### ⭐ Favorites")
    favorites = load_favorites()
    if favorites:
        for fid, fdata in favorites.items():
            ca, cb = st.columns([3, 1])
            with ca:
                label = fdata['title'][:24] + "…" if len(fdata['title']) > 24 else fdata['title']
                if st.button(f"📋 {label}", key=f"fav_open_{fid}"):
                    st.session_state["selected_recipe"] = fdata["id"]
            with cb:
                if st.button("🗑", key=f"fav_del_{fid}"):
                    del favorites[fid]
                    save_favorites(favorites)
                    st.rerun()
    else:
        st.caption("No favorites saved yet.")

# ── Tabs ───────────────────────────────────────────────────────────────────────
tab1, tab2 = st.tabs(["🔍 Recipe Finder", "📅 Meal Planner"])

# ════════════════════ TAB 1 ════════════════════
with tab1:
    col_ing, col_exc = st.columns([3, 2])
    with col_ing:
        ingredients_raw = st.text_input("🧺 Ingredients you have",
                                         placeholder="e.g. chicken, rice, broccoli")
    with col_exc:
        exclude_raw = st.text_input("🚫 Exclude ingredients",
                                     placeholder="e.g. peanuts, shellfish")

    if st.button("🔍 Find Recipes", type="primary", use_container_width=True):
        st.session_state["selected_recipe"] = None
        if not api_key:
            st.error("Please enter your Spoonacular API key in the sidebar.")
        elif not ingredients_raw.strip():
            st.warning("Please enter at least one ingredient.")
        else:
            ings = [i.strip() for i in ingredients_raw.split(",") if i.strip()]
            excs = [e.strip() for e in exclude_raw.split(",")    if e.strip()]
            with st.spinner("Searching for recipes…"):
                try:
                    res = search_by_ingredients(api_key, ings, excs,
                                                diet if diet != "None" else "",
                                                number=max_results)
                    st.session_state["search_results"] = res
                    if not res:
                        st.info("No recipes found. Try different ingredients.")
                except requests.exceptions.HTTPError as e:
                    st.error(f"API error: {e}")
                except Exception as e:
                    st.error(f"Something went wrong: {e}")

    results   = st.session_state["search_results"]
    favorites = load_favorites()
    meal_plan = load_meal_plan()

    if results:
        st.markdown(f'<div class="section-header">🍳 {len(results)} Recipes Found</div>',
                    unsafe_allow_html=True)
        for row_start in range(0, len(results), 3):
            row = results[row_start:row_start+3]
            cols = st.columns(3)
            for recipe, col in zip(row, cols):
                render_recipe_card(recipe, favorites, meal_plan, col)

    if st.session_state["selected_recipe"]:
        st.markdown("---")
        if st.button("✖ Close details"):
            st.session_state["selected_recipe"] = None
            st.rerun()
        elif api_key:
            render_recipe_details(api_key, st.session_state["selected_recipe"])
        else:
            st.error("Enter your API key to view recipe details.")

# ════════════════════ TAB 2 ════════════════════
with tab2:
    meal_plan = load_meal_plan()
    render_meal_planner(api_key, meal_plan)
