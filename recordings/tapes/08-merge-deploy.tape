# Detection-as-Code: dev deploy via apply-env.sh
# This is what deploy-dev.yml runs once the PR merges to main.

Output recordings/gifs/08-merge-deploy.gif

Require zsh
Require lakewatch

Set Shell "zsh"
Set FontSize 22
Set Width 2000
Set Height 1100
Set Theme "Catppuccin Mocha"
Set Padding 20
Set TypingSpeed 35ms

Hide
Show

Sleep 700ms
Type "# The merged YAML hits dev via lib/apply-env.sh"
Enter
Sleep 800ms
Type "cp demo/impossible-travel-good-example.yaml detections/credential-access/impossible-travel.yaml"
Enter
Sleep 1000ms
Type "./lib/apply-env.sh lakewatch-lab"
Sleep 300ms
Enter
Sleep 18000ms

Type "clear"
Enter
Sleep 700ms

Type "lakewatch --profile lakewatch-lab list rule | grep 'Impossible Travel'"
Sleep 300ms
Enter
Sleep 8000ms

Hide
Type "rm detections/credential-access/impossible-travel.yaml"
Enter
Show
