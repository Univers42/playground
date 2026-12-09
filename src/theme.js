const colorScheme = document.querySelector("#color-scheme");
const profiles = new Set(["midnight", "parchment", "imperial"]);
const currentProfile = document.documentElement.dataset.colorScheme;

colorScheme.value = profiles.has(currentProfile) ? currentProfile : "imperial";
colorScheme.addEventListener("change", () => {
  const selectedProfile = colorScheme.value;
  if (profiles.has(selectedProfile)) {
    document.documentElement.dataset.colorScheme = selectedProfile;
  }
});
