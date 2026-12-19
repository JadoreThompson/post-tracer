# Test resources

## `ensembledata_tt_post_info_full_2026-12-14.json`

- **Source:** `GET https://ensembledata.com/apis/tt/post/info`
- **Query parameters:** `new_version=false`, `download_video=false`
- **Captured:** 2026-12-14
- **API version:** none advertised by Ensemble Data at capture time
  (the OpenAPI `info.version` field was empty and the response has no
  envelope version). `full` identifies the default (`new_version=false`)
  response schema.
- **Used by:** `tests/socialmedia/test_tiktok.py`

## `tiktok_video_page_2026-12-19.html`

- **Source:** `GET https://www.tiktok.com/@ftbltonali/video/7715494441859042599`
  (public video page, logged out)
- **Captured:** 2026-12-19
- **Trimmed:** only the `__UNIVERSAL_DATA_FOR_REHYDRATION__` script is kept,
  and inside it only `__DEFAULT_SCOPE__["webapp.video-detail"]`.
- **Used by:** `tests/socialmedia/test_tiktok_scraper.py`
