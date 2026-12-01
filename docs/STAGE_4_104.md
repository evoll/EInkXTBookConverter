# Stage 4.104 — Xteink device profile consolidation

## Device geometry
- X4 Classic and X4 Pro now share one profile and preset. Their display target is 800×480; front-light/touch differences do not change the image geometry.
- CrossPoint was removed as a separate target because its 800×480 image profile duplicated the X4 family.
- Xteink X3 has its own profile, with 792×528 panel geometry and a 792 px maximum side.

The X3 pixel geometry is based on the panel configuration used by the community X3 firmware implementation; the manufacturer's product specification confirms the 3.7-inch, 259 PPI display but does not publish the pixel matrix on its product page. The preset therefore uses the commonly documented 792×528 panel geometry, and this provenance is intentionally explicit.

## Application changes
- Desktop and browser profile selectors now offer Generic, X4 Classic / X4 Pro, Xteink X3 and Custom.
- Device presets now offer Balanced, X4 Classic / X4 Pro, Xteink X3, Archive and Compact.
- Old Desktop QSettings and browser localStorage profile values (x4_classic, x4_pro, crosspoint) are migrated to x4.
- Legacy serialized preset names remain accepted by the options factory for compatibility, but are no longer listed as current presets.

## Validation
- Added option tests for canonical profile names, legacy profile migration and X3/X4 image bounds.
- Added image optimizer tests that verify the profile-specific maximum image dimensions.
- GitHub Actions status has not been checked for the final commit; no test/CI success is claimed.
