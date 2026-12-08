import { renderArticle } from "./render.js";

const article = document.querySelector("#article");

try {
  article.innerHTML = renderArticle();
} catch (error) {
  console.error("No se pudo renderizar README.md.", error);
  article.textContent = "No se pudo cargar el artículo. Inténtalo de nuevo más tarde.";
  article.setAttribute("role", "alert");
}
