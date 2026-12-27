# Learn Once Links

An optional add-on for [Learn Once](https://github.com/RafaelChatz/learn-once-skill/tree/main/plugins/learn-once). With it, you send Claude a link to a YouTube video or an Instagram post, and it gets the text by itself. Without it, you paste the transcript or send screenshots, and everything else works the same.

## Before you install it

[YouTube's terms](https://www.youtube.com/t/terms) and [Instagram's terms](https://help.instagram.com/581066165581870) don't allow automated access without their permission. So decide for yourself whether to use this. That is why it is separate from the main plugin.

## Install

The main plugin comes first ([how](https://github.com/RafaelChatz/learn-once-skill#install)). Then, in a terminal:

```bash
claude plugin install learn-once-links@learn-once
```

It also needs these programs. It never installs them itself:

- [`yt-dlp`](https://github.com/yt-dlp/yt-dlp): `uv tool install "yt-dlp[default,curl-cffi]"`
- Optional: `ffmpeg`, to look at code or diagrams in a video
- Optional: [`instaloader`](https://instaloader.github.io), to list the posts of an Instagram account: `uv tool install instaloader`

## Use it

| You want to | Say something like |
|---|---|
| Learn from a video | "Make a lesson from this video: https://youtu.be/..." |
| Combine sources | "Make a lesson from chapter 7 and this video: https://youtu.be/..." |
| Follow a course | "Put this playlist on my list: https://www.youtube.com/playlist?list=..." |
| Learn from a post | "Make flashcards from this post: https://www.instagram.com/p/..." |
| Look through an account | "What can I learn from @account?" |

**YouTube.** Claude reads the captions, so a video without captions doesn't work. It takes single pictures when something is shown on the screen. The video itself isn't saved.

**Instagram.** Claude reads public posts without logging in and never asks for your password. For a reel, it saves the video in a temporary folder to hear what is said. Instagram shows little without logging in and often refuses. Then send screenshots, paste the caption, or give Claude a video you saved. This part was tested with sample data, not yet with real Instagram links.

## If something doesn't work

- **A video can't be read**: check that it has captions, then update `yt-dlp` (`uv tool upgrade yt-dlp`). YouTube changes often and old versions stop working.
- **"Instagram is blocked on this computer"**: a block list, such as one in your hosts file, or your DNS or VPN keeps it out. Claude leaves that alone. Send screenshots instead.

## License

[MIT](LICENSE)
