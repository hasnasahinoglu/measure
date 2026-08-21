/**
 * Reçete seçici — docs/05-UI_SPEC.md §3.
 *
 * Reçeteler backend'de **kod modülüdür** (`app/recipes/parts/*.py`); arayüzde
 * oluşturulamaz, düzenlenemez, silinemez. Burada yapılan tek iş: listeyi çekip
 * dropdown'a basmak ve seçileni aktif etmek.
 */

function recipeOptionLabel(recipe) {
  const thickness = recipe.part_thickness_mm
    ? ` · ${recipe.part_thickness_mm} mm`
    : "";
  return `${recipe.display_name || recipe.name}${thickness}`;
}

function renderRecipeSelect() {
  const select = document.getElementById("recipe-select");
  if (!select) return;

  select.innerHTML = "";
  if (!state.recipes.length) {
    const option = document.createElement("option");
    option.value = "";
    option.textContent = "— Reçete bulunamadı —";
    select.appendChild(option);
    select.disabled = true;
    return;
  }

  select.disabled = false;
  state.recipes.forEach((recipe) => {
    const option = document.createElement("option");
    option.value = recipe.name;
    option.textContent = recipeOptionLabel(recipe);
    option.title = recipe.description || "";
    select.appendChild(option);
  });
  select.value = state.activeRecipe || state.recipes[0].name;
  renderRecipeHint();
}

function renderRecipeHint() {
  const el = document.getElementById("recipe-hint");
  if (!el) return;
  const recipe = state.recipes.find((r) => r.name === state.activeRecipe);
  if (!recipe) {
    el.textContent = "";
    return;
  }
  const needs = [];
  if (recipe.requires_robot) needs.push("robot");
  if (recipe.requires_laser) needs.push("lazer");
  el.textContent = recipe.description + (needs.length ? ` (gerekli: ${needs.join(", ")})` : "");
}

async function loadRecipes() {
  try {
    const res = await fetch(`${API_BASE}/api/recipes`);
    if (!res.ok) return;
    const data = await res.json();
    state.recipes = data.recipes || [];
    state.activeRecipe = data.active_recipe || state.recipes[0]?.name || null;
  } catch (_) {
    state.recipes = [];
  }
  renderRecipeSelect();
  if (typeof updateMeasureButtonState === "function") updateMeasureButtonState();
}

async function activateRecipe(name) {
  if (!name) return;
  try {
    const res = await fetch(`${API_BASE}/api/recipes/${encodeURIComponent(name)}/activate`, {
      method: "POST",
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.message || "Reçete seçilemedi");
    state.activeRecipe = data.active_recipe;
    state.recipes = data.recipes || state.recipes;
    renderRecipeSelect();
    showToast(`Aktif reçete: ${state.activeRecipe}`);
  } catch (err) {
    showToast(err.message || "Reçete seçilemedi");
    renderRecipeSelect();
  }
  if (typeof updateMeasureButtonState === "function") updateMeasureButtonState();
}

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("recipe-select")?.addEventListener("change", (e) => {
    activateRecipe(e.target.value);
  });
});
