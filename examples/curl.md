# cURL examples

Set your RapidAPI application key without placing it in shell history:

```bash
read -rsp "RapidAPI key: " RAPIDAPI_KEY
export RAPIDAPI_KEY
echo
```

## Analyze JSON

```bash
curl --fail-with-body \
  --request POST \
  --url "https://shelf-ai-vision.p.rapidapi.com/v1/analyze" \
  --header "X-RapidAPI-Key: ${RAPIDAPI_KEY}" \
  --header "X-RapidAPI-Host: shelf-ai-vision.p.rapidapi.com" \
  --form "image=@shelf.jpg"
```

## Visualize image

```bash
curl --fail-with-body \
  --request POST \
  --url "https://shelf-ai-vision.p.rapidapi.com/v1/visualize" \
  --header "X-RapidAPI-Key: ${RAPIDAPI_KEY}" \
  --header "X-RapidAPI-Host: shelf-ai-vision.p.rapidapi.com" \
  --form "image=@shelf.jpg" \
  --output shelf-annotated.jpg
```

Do not set `Content-Type` manually. cURL adds the multipart boundary when
`--form` is used.
