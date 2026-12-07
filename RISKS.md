# Risks

| Risk | What could go wrong | How I fixed it or would fix it |
|------|---------------------|--------------------------------|
| XSS on the dashboard | A sensor ID or unit containing HTML/JavaScript runs in the browser of anyone viewing the dashboard. | Fixed: all user-supplied fields are escaped with `html.escape` (covered by test A8). |
| Unlimited memory growth | Anyone can keep posting readings until the server runs out of memory and crashes. | Fixed: the store is a `deque(maxlen=10000)`, so the oldest reading is dropped once the cap is reached. |
| No authentication on `POST /readings` | Anyone who can reach the API can submit fake readings and corrupt the stats and dashboard. | Would fix: require an API key header on `POST /readings`, checked against a key read from an environment variable. |
