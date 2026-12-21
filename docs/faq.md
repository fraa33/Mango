# FAQ

**Does Mango upload my files?**
No. Everything stays local; there are no runtime network operations.

**Where do outputs go?**
Always beside the original file. On name collisions `(2)`, `(3)`, … are
appended. Originals are never modified.

**Which key activates the wheel?**
Alt by default; F8 and Ctrl+Space are optional in settings. Fn was tested on
the reference keyboard and produced no native events.

**Why did a conversion produce no output?**
Compression skips copies without savings; unsupported source/target
combinations simply have no wheel sector.

**What happens with animated images?**
The first frame is exported.

**How do I disable autostart?**
Tray → Settings → uncheck "Launch Mango when I sign in". This edits the
per-user Run key.