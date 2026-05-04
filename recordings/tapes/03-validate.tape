# Detection-as-Code: schema validation catches mistakes locally
# Edit a rule, break it, validate, fix it, validate again.

Output recordings/gifs/03-validate.gif

Require zsh
Require bat
Require make

Set Shell "zsh"
Set FontSize 16
Set Width 2000
Set Height 1100
Set Theme "Catppuccin Mocha"
Set Padding 20
Set TypingSpeed 35ms

Hide
Show

Sleep 700ms
Type "make validate"
Sleep 300ms
Enter
Sleep 7000ms

Type "clear"
Enter
Sleep 700ms

Type "# Introduce a typo in severity"
Enter
Sleep 800ms
Type "sed -i.bak 's/severity: High/severity: Hi/' detections/credential-access/password-spraying.yaml"
Enter
Sleep 1500ms
Type "make validate"
Sleep 300ms
Enter
Sleep 8000ms

Type "clear"
Enter
Sleep 700ms

Type "# Restore the file"
Enter
Sleep 800ms
Type "mv detections/credential-access/password-spraying.yaml.bak detections/credential-access/password-spraying.yaml"
Enter
Sleep 1000ms
Type "make validate"
Sleep 300ms
Enter
Sleep 7000ms
