# Native MOBI and KF8 import scope

The native Python converter reads unencrypted PalmDB/MOBI6 and KF8/AZW3 containers. It also recognizes the KF8 portion of supported MOBI/KF8 combo containers and accepts AZW8 extensions containing KF8 data (not KFX).

| Feature | MOBI6 | KF8/AZW3 |
| --- | --- | --- |
| Text compression | Raw, PalmDOC, HUFF/CDIC | Raw, PalmDOC, HUFF/CDIC |
| Text encodings | UTF-8, Windows-1252, Shift-JIS | UTF-8, Windows-1252 |
| Metadata | Supported EXTH fields | Supported EXTH fields |
| Raster images and cover | Recognized MOBI record resources | Recognized embedded resources |
| Text structure | HTML-like markup | Primary XHTML skeleton/fragment reconstruction |
| Navigation | Limited markup support | Supported NCX labels, hierarchy, position targets and resolvable internal links |

Importers map readable content to the native book model for conversion to other supported formats. Browser-local and offline Android converters have separate implementations and limits; their feature coverage is not assumed to be identical.

Not supported: DRM/encryption, embedded fonts, full proprietary Kindle markup and resource preservation, and KFX through the MOBI/KF8 importers. Some complex navigation, CSS, SVG and other auxiliary resources may be missing or simplified in converted output. Native conversion may record diagnostics or reject unsupported or malformed inputs. The optional Calibre backend can be used for compatible, unencrypted books when installed.
