import { renderArticle } from "./render.js";

const article = document.querySelector("#article");

try {
  article.innerHTML = renderArticle().html;
} catch (error) {
  console.error("No se pudo renderizar index.omd.", error);
  article.textContent = "No se pudo cargar el artículo. Inténtalo de nuevo más tarde.";
  article.setAttribute("role", "alert");
}
