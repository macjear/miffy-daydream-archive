import os
import json
import random
from flask import Flask, render_template, abort, request
from PIL import Image

app = Flask(__name__)

IMAGE_FOLDERS = {
    "wallpapers": "static/wallpapers",
    "graphics": "static/graphics",
    "banners": "static/banners",
    "icons": "static/icons",
}

VALID_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif")
TAGS_FILE = "tags.json"
THUMBS_ROOT = "static/thumbs"
THUMB_SIZE = (900, 900)  # px, keep it big but lighter than original


def load_tags():
    if not os.path.exists(TAGS_FILE):
        return {}
    with open(TAGS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def load_images(category):
    folder = IMAGE_FOLDERS.get(category)
    if not folder or not os.path.isdir(folder):
        return []

    files = []
    for name in os.listdir(folder):
        if name.lower().endswith(VALID_EXT):
            files.append(f"{category}/{name}")
    return sorted(files)


def ensure_thumbnail(rel_path):
    rel_path = rel_path.replace("\\", "/")  # ensure forward slashes always

    original_path = os.path.join(app.static_folder, rel_path)
    thumb_rel = "thumbs/" + rel_path  # force correct URL format
    thumb_path = os.path.join(app.static_folder, thumb_rel)

    os.makedirs(os.path.dirname(thumb_path), exist_ok=True)

    if not os.path.exists(original_path):
        return None

    if not os.path.exists(thumb_path):
        try:
            img = Image.open(original_path)
            img.thumbnail(THUMB_SIZE)
            img.save(thumb_path)
        except Exception as e:
            print("thumbnail error:", e)
            return rel_path  # fallback

    return thumb_rel



def build_gallery_items(category, active_tag=None):
    """
    returns list of dicts:
    { "full": "wallpapers/a.png", "thumb": "thumbs/wallpapers/a.png", "name": "a.png" }
    filtered by active_tag if given.
    """
    tags_map = load_tags()
    images = load_images(category)

    if active_tag:
        images = [
            img for img in images
            if active_tag in tags_map.get(img, [])
        ]

    items = []
    for rel in images:
        thumb_rel = ensure_thumbnail(rel) or rel
        items.append({
            "full": rel,
            "thumb": thumb_rel,
            "name": rel.split("/")[-1],
            "tags": tags_map.get(rel, [])
        })
    return items


def get_category_tags(category):
    tags_map = load_tags()
    all_tags = set()
    prefix = f"{category}/"
    for key, tag_list in tags_map.items():
        if key.startswith(prefix):
            all_tags.update(tag_list)
    return sorted(all_tags)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/<category>")
def gallery(category):
    if category not in IMAGE_FOLDERS:
        abort(404)

    active_tag = request.args.get("tag") or None
    items = build_gallery_items(category, active_tag=active_tag)
    available_tags = get_category_tags(category)
    tagline = "if you need me, i'll be dreaming up parallel worlds"

    return render_template(
        "gallery.html",
        category=category,
        items=items,
        tagline=tagline,
        available_tags=available_tags,
        active_tag=active_tag,
    )


@app.route("/random")
def random_art():
    category = request.args.get("category")
    tagline = "if you need me, i'll be dreaming up parallel worlds"

    # if category passed, limit random to that
    if category:
        if category not in IMAGE_FOLDERS:
            abort(404)
        items = build_gallery_items(category)
    else:
        # from all categories
        items = []
        for cat in IMAGE_FOLDERS.keys():
            items.extend(build_gallery_items(cat))

    if not items:
        abort(404)

    pick = random.choice(items)
    print("RANDOM PICK:", pick)
    return render_template(
        "random.html",
        item=pick,
        tagline=tagline,
        category=category,
    )
    
    
@app.route("/edit-tags")
def edit_tags():
    tags = load_tags()
    all_images = []
    for cat in IMAGE_FOLDERS.keys():
        for img in load_images(cat):
            all_images.append(img)
    return render_template("edit_tags.html", tags=tags, all_images=all_images)

@app.post("/api/save-tags")
def save_tags_api():
    data = request.get_json()
    with open(TAGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    return {"status": "ok"}


if __name__ == "__main__":
    app.run(debug=True)
