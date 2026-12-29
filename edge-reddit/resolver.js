// Injected only after clicking the extension on the active Reddit page.
// No cookies API, no extraction of credentials, no external transmission.
async function resolveRedditManifest() {
  if (location.protocol !== "https:" || !["www.reddit.com","reddit.com"].includes(location.hostname))
    return {error:"Открой пост на reddit.com."};
  const match=location.pathname.match(/^\/r\/([A-Za-z0-9_]+)\/comments\/([A-Za-z0-9]+)(?:\/|$)/);
  if (!match) return {error:"Открой саму публикацию (а не ленту или список)."};
  const api=new URL("/r/"+match[1]+"/comments/"+match[2]+"/.json?raw_json=1",location.origin);
  try {
    const response=await fetch(api.href,{credentials:"same-origin",cache:"no-store",redirect:"error",headers:{"Accept":"application/json"}});
    if (!response.ok) return {error:"Reddit отказал в доступе к данным (HTTP "+response.status+"). Проверь вход в аккаунт."};
    const payload=await response.json();
    const post=payload?.[0]?.data?.children?.[0]?.data;
    if (!post || post.id!==match[2]) return {error:"Reddit не вернул данные нужной публикации."};
    if (post.subreddit_type && post.subreddit_type!=="public") return {error:"Поддерживаются только публичные публикации."};
    const source=[post,...(Array.isArray(post.crosspost_parent_list)?post.crosspost_parent_list:[])].find(x=>x?.secure_media?.reddit_video||x?.media?.reddit_video);
    if (!source) return {error:"У публикации нет собственного видео Reddit."};
    const video=source.secure_media?.reddit_video||source.media?.reddit_video;
    for (const raw of [video.dash_url,video.hls_url]) {
      try {
        const u=new URL(raw);
        if (u.protocol==="https:" && u.hostname==="v.redd.it" && !u.username && !u.password && !u.port && /^\/[a-z0-9_-]+\/(?:DASHPlaylist\.mpd|HLSPlaylist\.m3u8)$/i.test(u.pathname)) {
          return {url:u.origin+u.pathname};
        }
      } catch {}
    }
    return {error:"В ответе нет открытой ссылки на форматы видео."};
  } catch {
    return {error:"Не удалось получить метаданные в сессии Edge. Проверь интернет и доступ к публикации."};
  }
}
if(typeof module!=="undefined") module.exports=resolveRedditManifest;
