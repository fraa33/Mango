# Tasks
- [x] Implement engine; verify image/PDF/media conversions (six tests)
- [x] Verify native keyboard hook install/release
- [x] Render and inspect radial wheel; test target hit detection
- [x] Implement tray, settings, activation, Shell lookup and OLE drop handler
- [x] Package Windows executable
- [ ] Verify actual Explorer selection, tap Alt, real drag/drop and desktop
- [ ] Verify rename/multiselection exclusions, DPI, multi-monitor, tray settings/startup
- [ ] Explicit interaction state machine and asynchronous Shell selection
- [ ] Codec-capability gating and per-media progress
- [ ] Office/document backends; PDF-to-DOCX only with a suitable engine
- [ ] Hover/closing/success animations, tools, benchmarks, installer and release audit

- [x] Markdown/TXT targets, five-format wheel, visible launch screen (10 automated tests pass; renders inspected)

- [x] Adaptive wheel removes source/unsupported formats; source-folder enforcement verified across folders
- [x] Animated completion feedback and reduced-motion lifecycle tested
- [x] Silent startup command and lazy codec imports tested
- [ ] Validate actual Windows sign-in startup after reboot

- [x] Alt activation replaces Shift; seven callback regression cases pass (22 total tests)
- [ ] Real Explorer Alt tap and drag+Alt acceptance, including native menu behavior

- [x] Native Fn diagnostic: API registers, physical Fn produces zero events on this keyboard (user confirmed)
- [x] Return to Alt; expose hook/selection diagnostics and relax tap timing; 30 tests pass
- [x] User confirmed physical Alt activation opens wheel with current packaged build
