---
name:        images-and-attachments
description: "Use when an image or PDF is too big, a provider refuses an image, or the human pastes an image."
---


# Images and attachments

**Use when** an image or PDF is too big for the provider, an image is refused, or the human pastes an image into the composer.

- Covers what the `attachments` tool's description lacks; it says how to drop, shrink and restore


## Shrink or drop

- **Shrink when the picture is still needed:** you will look at it again
- **Drop when it is not:** a one-off screenshot you have already read
- **Restore only for a later need:** it costs context again


## Pasted images

- **They arrive as attachments:** each is saved under the microspace's `tmp/pasted/`, and the message carries an `[attached: ...]` note naming the files
- **The app has already made them safe for the provider:** any format it can read is accepted, and one over 2048 px on the long side or 3.5 MB is re-encoded and shrunk
- **A paste that is not an image,** or still too large, is refused in the app, and never reaches you


## Your own images

- **`read-binary` shows you an image or a PDF,** as a real attachment
- **An SVG needs `render-svg-to-png` first:** see that skill
