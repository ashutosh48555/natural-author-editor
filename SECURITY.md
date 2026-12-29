# Security

The skill is Markdown plus one Python script. The script reads the files you name, runs `git show` when you pass `--git`, and prints to the terminal. It opens no network connection and writes no file.

A security problem here is, for example, a text that makes an agent follow instructions hidden in the draft it is editing, or an input that makes the script hang.

If the repository's Security tab offers **Report a vulnerability**, use that. Otherwise open an issue that says only that you found a security problem, without details, and we'll agree on a private way to share them. Don't put private text in a public issue.

Only the latest release gets fixes.
