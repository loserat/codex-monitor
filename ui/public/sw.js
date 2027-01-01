// Sensitive statistics and authentication always stay network-only.
self.addEventListener('fetch', (event) => {
  if (event.request.mode === 'navigate')
    event.respondWith(
      fetch(event.request).catch(
        () =>
          new Response(
            '<meta charset="utf-8"><meta name="viewport" content="width=device-width"><p lang="de">Codex Monitor ist offline. Bitte mit dem lokalen Netzwerk verbinden und <a href="/">erneut laden</a>.</p><p lang="en">Codex Monitor is offline. Connect to your local network and <a href="/">reload</a>.</p>',
            { headers: { 'Content-Type': 'text/html' } },
          ),
      ),
    )
})
self.addEventListener('notificationclick', (event) => {
  event.notification.close()
  event.waitUntil(self.clients.openWindow('/#hinweise'))
})
