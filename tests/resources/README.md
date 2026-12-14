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
