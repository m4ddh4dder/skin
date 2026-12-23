# Shortfuse2 for Kodi

Shortfuse2 is an original, lightweight Kodi skin focused on a clear 1920x1080 interface and low-power devices, including ARM-based Kodi systems. Its horizontal hub menu and compact poster shelves use local Kodi library art; it avoids background video, blur, heavy transitions, and third-party runtime add-ons.

The skin add-on ID is `skin.shortfuse2`. The companion installer add-on is `repository.m4ddh4dder.skin`.

## Build the repository ZIP

Requires Python 3.9 or newer; the builder uses only the Python standard library.

```powershell
python scripts\build_repository.py
```

The command writes:

- `dist\repository.m4ddh4dder.skin-1.0.0.zip` — install this ZIP in Kodi using **Add-ons → Install from zip file**.
- `dist\site\addons.xml.gz` and `dist\site\addons.xml.gz.sha256` — the repository index and checksum.
- `dist\site\skin.shortfuse2\skin.shortfuse2-0.2.0.zip` — the skin package served by the repository.

After adding the repository ZIP in Kodi, open **Install from repository → Shortfuse2 Add-on Repository → Look and feel → Skin → Shortfuse2**, then install and select the skin.

## Publish the feed

The GitHub Actions workflow builds the same artifacts, publishes `dist\site` to GitHub Pages, and uploads the repository installer ZIP as a workflow artifact. Enable **Settings → Pages → Build and deployment → Source: GitHub Actions** once for the repository. The repository add-on points at `https://m4ddh4dder.github.io/skin/`.

For a local-only install without publishing a repository feed, install `dist\site\skin.shortfuse2\skin.shortfuse2-0.2.0.zip` directly through Kodi's **Install from zip file**.

## Compatibility and design

The add-on declares the Kodi 21 (Omega) GUI API requirement (`xbmc.gui` 5.17.0), provides a single 1920x1080 16:9 layout, and is platform-independent. ARM compatibility follows from being an XML skin rather than a native binary add-on. The skin is intentionally self-contained and does not include third-party skin code or artwork.

The package builder validates add-on XML and screen XML before packaging. Run its tests with:

```powershell
python -m unittest discover -s tests -v
```
