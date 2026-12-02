## Stage 4.119 — reconcile browser format-policy documentation

The WebAssembly route policy already enables browser output routes for MOBI6, AZW3/AZW8 KF8, reflowed PDF and AZW. The previous guide omitted these enabled IDs. Documentation now reflects the implemented route set and distinguishes the browser's disabled KFX output from the optional native KFX backend.

A regression assertion ensures browser conversion rejects KFX output route ID 10.

Package version: 0.4.81.
