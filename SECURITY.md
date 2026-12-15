# Security

Kanca is a Blender and Godot tool for local development and trusted local networks.

## Network defaults

- The Blender server and Godot client use `127.0.0.1` by default.
- The protocol does not provide authentication or encryption.
- Binding the server to a shared address such as `0.0.0.0` allows processes on the
  same network to connect. Do this only on a trusted, isolated network.
- Kanca Studio and the demo project are intended for local development workflows.

## File safety

- Open `.blend`, `.glb`, `.tscn` and add-on files only from sources you trust.
- Blender files can contain embedded scripts. Keep automatic script execution
  disabled for untrusted scenes.
- The installer writes only to the Blender script directory and Godot project
  directory that you explicitly select.

## Reporting

Report security issues through GitHub's private vulnerability reporting rather
than a public issue: <https://github.com/MmuradC/Kanca-Tool/security/advisories/new>.
