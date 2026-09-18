"""Webcam list ported from ArcticDashboard's `src/config/webcams.js`.

NOTE on data quality: this is the real, currently-committed config from the
predecessor project — not something invented for this port. However, in the
source file the two `"image"`-type entries (the only ones this module can
actually analyze — see `service.py`) were already annotated
`// Example scientific direct link`, i.e. they were placeholders in the old
project too, not confirmed-working URLs. They should be verified/replaced
with real webcam feeds before this goes to production. The two `"iframe"`
entries are real YouTube embeds but are skipped by the vision pipeline
entirely (no raw frame available to analyze, CORS/display-only).

`lat`/`lon` (where present) are the real town's coordinates, used only by the regional map's
webcam-pins layer (frontend/src/config/webcamPins.js mirrors these statically — see that
file). `lapland` intentionally has no coordinates: it's a generic regional label, not a
specific town, so there's no single point to pin. `rovaniemi` carries coordinates even though
it's iframe-only/not vision-analyzed, since it's still a real specific town worth pinning.
"""

WEBCAMS: list[dict] = [
    {
        "id": "lapland",
        "name": "Lapland, Finland",
        "type": "iframe",
        "url": (
            "https://www.youtube.com/embed/rKfecmmzzw0"
            "?autoplay=1&mute=1&loop=1&playlist=rKfecmmzzw0&controls=0&modestbranding=1&rel=0"
        ),
    },
    {
        "id": "rovaniemi",
        "name": "Rovaniemi, Finland",
        "type": "iframe",
        "url": (
            "https://www.youtube.com/embed/ccTVAhJU5lg"
            "?autoplay=1&mute=1&loop=1&playlist=ccTVAhJU5lg&controls=0&modestbranding=1&rel=0"
        ),
        "lat": 66.5,
        "lon": 25.7,
    },
    {
        "id": "muonio-allsky",
        "name": "Muonio (All-Sky)",
        "type": "image",
        # TODO: verify/replace — placeholder inherited from ArcticDashboard's config.
        "url": "https://images.aurorawebcams.com/cameras/finland/muonio/latest.jpg",
        "lat": 67.96,
        "lon": 23.68,
    },
    {
        "id": "abisko-allsky",
        "name": "Abisko (All-Sky)",
        "type": "image",
        # TODO: verify/replace — placeholder inherited from ArcticDashboard's config.
        "url": "https://images.aurorawebcams.com/cameras/sweden/abisko/latest.jpg",
        "lat": 68.35,
        "lon": 18.79,
    },
]
