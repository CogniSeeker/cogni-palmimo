# palmimo-app-template

This is a template for apps that run on Palmimo DevKit. You can install, launch, and update
them from Palmimo Portal, the DevKit’s management interface.

The template includes the following files.

| File | Purpose |
|---|---|
| `palmimo.toml` | The manifest that tells Portal how to list the app, build its settings form, and launch it |
| `main.py` | A sample that logs the values set in Portal without accessing any hardware |
| `.gitignore` | Keeps files such as `.venv/` out of commits |

The template leaves out `pyproject.toml` and `uv.lock` on purpose. Running `uv init` and `uv add` in step 2
creates these files and installs the latest version of palmimo-sdk available at the time.

## Try the face-turn app

From the repository root, run the webcam preview on your Mac.

```bash
uv run --locked python face_turn.py
```

Allow camera access if macOS prompts. The preview highlights detected faces
and shows **TURN LEFT**, **TURN RIGHT**, or **STOP**. Move into the camera view
from either side, then leave the frame to test the stop. Press **Q** or **Esc**
with the preview focused to exit. Use `--camera 1` to select a second webcam.

To reproduce a test with a recording, run the app with a video path.

```bash
uv run --locked python face_turn.py --video path/to/clip.mp4
```

Add `--headless` to print decisions without a preview window. The detector
starts a turn after two consecutive frames containing a face and stops after
three clear frames or two seconds of turning, whichever comes first. Three
clear frames are required before another turn after a timeout. Face detection
runs locally without an API key.

The default `palmimo.toml` launches face-turn on Palmimo. Start with the
**live** parameter off to check camera detections in the logs, then enable it
when ready to test physical movement. The original wave-and-nod demo uses
`palmimo.wave-nod.toml`. You can also launch face-turn from the app directory
on the robot.

```bash
uv run --locked python face_turn.py --head-camera --live
```

Use `--head-camera` alone to check the robot camera and decision logs without
moving the servos. The bundled
[OpenCV Zoo YuNet model](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet)
is distributed with its [MIT license](models/yunet-license.txt).

## 1. Development

### Prerequisites

- [uv](https://docs.astral.sh/uv/)
- git
- A Palmimo DevKit on the same network and a browser you can use to sign in to its Portal

### Create your repository from the template

On this GitHub repository, select **Use this template** → **Create a new repository**.
Create the repository under your account or organization, then clone it.

```bash
git clone https://github.com/<owner>/<repo>.git
cd <repo>
```

### Set up the Python project

```bash
uv init --app --python 3.13
uv add palmimo-sdk
```

- `uv init` creates `pyproject.toml` and `.python-version`. It leaves the template’s `main.py`, `README.md`, and `.gitignore` intact.
- `uv add palmimo-sdk` installs the latest version of palmimo-sdk and creates `uv.lock`.
- `--python 3.13` selects the Python version already on the DevKit. If you specify another version, Portal downloads it during installation, which makes the first install take longer.

Try running the sample locally.

```bash
uv run python main.py --message "テスト" --repeat 2
```

### Build your app

1. Edit `name` and `description` in `palmimo.toml` to match your app.
   - `name` can contain up to 40 lowercase English letters, digits, and hyphens. It must start with a letter.
   - The app ID on the device is `<source>.<name>`. The source is the repository owner for a GitHub install and `zip` for a ZIP install.
2. Edit `main.py`. For how to use `palmimo_sdk`, see the [palmimo-devkit documentation](https://github.com/Jizai-inc/palmimo-devkit/tree/main/doc).
3. Edit `palmimo.toml` as needed.
   - `command` defines the startup command. Portal runs it through `uv run` in the app directory.
   - `[params.*]` defines settings you can change in Portal. The corresponding setting value replaces each `{name}` placeholder in `command`.
   - `devices` declares the hardware the app uses. Use `motor_display` for servos, `camera` for the camera, and `audio` for the microphone and speaker. The app can open only the devices it declares.
   - `[env.*]` declares secrets such as API keys. Enter their values on the **Environment Variables** screen in Portal.

   See the [manifest specification](https://github.com/Jizai-inc/palmimo-devkit/blob/main/doc/reference/app-manifest.md) for the full format.

4. Commit and push the changes, including `pyproject.toml`, `uv.lock`, and `.python-version`.

```bash
git add .
git commit -m "My first Palmimo app"
git push
```

Always commit `uv.lock`. Portal uses it to install the same dependency versions on the DevKit that you use locally.

### Palmimo SDK motions

The SDK provides 18 named motions, including idle. Pass any command name below
to `robot.set_motion(name)`. Names on the same row select the same motion.

| Motion | Command names | What it does |
|---|---|---|
| Idle | `idle`, `stop` | Ease back to the neutral stance |
| Forward | `forward` | Walk forward |
| Backward | `backward` | Walk backward |
| Strafe left | `strafe_left` | Walk sideways to the left |
| Strafe right | `strafe_right` | Walk sideways to the right |
| Rotate left | `rotate_left` | Turn counterclockwise in place |
| Rotate right | `rotate_right` | Turn clockwise in place |
| Creep | `creep` | Walk slowly, moving one leg at a time |
| Dance | `dance` | Sway the body |
| Body tilt | `body_tilt`, `tilt` | Tilt the body side to side |
| Push-up | `pushup`, `push_up` | Lift and lower the body |
| Wave | `wave`, `wave_right`, `wave_left` | Wave a front leg, using the right leg by default |
| Two-leg wave | `wave_both` | Lift and wave both front legs |
| Clap | `clap` | Move the front feet toward each other and back apart |
| Bow | `bow` | Dip the chest and head, then rise |
| Stretch | `stretch` | Extend the body upward with the feet planted, then lower |
| Nod | `nod` | Nod the head |
| Head shake | `head_shake`, `shake_head` | Shake the head side to side |

For a local preview, instantiate `Palmimo()` without a driver, select a motion,
and call `step_n()` to compute servo targets. On the robot, `run(seconds=...)`
advances the selected motion at the control rate.

The SDK also supports custom timed poses via `play_keyframes()`. Head aiming
(`look()`), expressions (`set_expression()`), and speech (`say()`) are separate
APIs. Expressions and speech require the corresponding peripherals.

See the [SDK motion reference](https://docs.palmimo.dev/reference/motions/) and
[Python API reference](https://docs.palmimo.dev/reference/api-reference/) for details.

## 2. Install on the DevKit (upload)

There are three ways to install an app. **Installing from GitHub is recommended.** After you push changes, you can update the app from Portal.

### Install from GitHub (public repository)

1. In Portal, open **Apps** and click **Add App**.

   ![App list](docs/images/01-apps.jpg)

2. In the **GitHub URL** tab, enter the repository URL and branch or tag, then click **Install**.
   If `palmimo.toml` is outside the repository root, enter its directory in **Subdirectory**.

   ![Add an app from a GitHub URL](docs/images/02-add-github.jpg)

3. On the confirmation screen, check the **ID** (the app’s name on the device) and click **Install**. If an app with the same name already exists, Portal adds a suffix such as `-2`. You can also change the name here.

   ![Confirm installation](docs/images/03-install-dialog.jpg)

4. Once installation finishes, Portal opens the app’s page.

   ![App details](docs/images/04-app-detail.jpg)

### Install from GitHub (private repository)

For a private repository, register an access token in Portal first.

1. In GitHub, create a **fine-grained personal access token**. Select the repository and grant only **Contents: Read-only**.
2. In Portal, go to **Git Credentials** → **Add Credentials**, enter the **Host / Owner** (for example, `github.com/<owner>`) and the token, then save.
   Portal stores one credential per owner. Saving again for the same owner replaces the existing credential.

   ![Add Git credentials](docs/images/09-git-credentials.jpg)

3. Follow the same installation steps as for a public repository.

### Install from a ZIP file

You can install from a ZIP file if you aren’t using GitHub. **Apps installed from ZIP files have no built-in update option** (see below).

1. Create a ZIP file. With `git archive`, it contains only committed files. Leave out `.venv/`. Portal cannot install ZIP files that contain symbolic links.

   ```bash
   git archive -o my-app.zip HEAD
   ```

2. In **Add App**, open the **Zip** tab, select the ZIP file, and click **Install**.

   ![Add an app from a ZIP file](docs/images/10-add-zip.jpg)

The ZIP file can be up to 200 MB, with a total extracted size of up to 1 GB.

## 3. Launch and configure the app

1. On the app page, enter values under **Parameters** and click **Save Parameters**.

   ![Configure parameters](docs/images/05-params.jpg)

2. Click **Start** in the top right to see the app’s output under **Logs**. Click **Stop** to stop it.

   ![Logs](docs/images/06-logs.jpg)

- Select **Autostart** to launch this app automatically when the DevKit powers on.
- While the app is running, Portal prevents you from installing, updating, or deleting other apps.

## 4. Update the app

### Apps installed from GitHub

1. Make and commit your changes locally, then push them to GitHub. If you add dependencies, commit `uv.lock` as well.

   ```bash
   git commit -am "Update my app"
   git push
   ```

2. On the app’s Portal page, go to **Source & Updates** and click **Check for Updates**. If there is a new commit, Portal shows **Update Available**. Click **Update**.

   ![Update available](docs/images/07-update-available.jpg)

3. Once the update finishes, **Commit** shows the commit you pushed. Your parameters, autostart setting, and environment variables are preserved.

   ![After the update](docs/images/08-updated.jpg)

- Click **Stop** before updating a running app.
- To change the branch or tag, select **Edit** under **Source & Updates**.
- If you installed from a tag, create a new tag and use **Edit** to switch to it.

### Apps installed from a ZIP file

For apps installed from ZIP files, select **Delete This App** on the app page, then install the new ZIP file.
Make a note of your parameters and other settings first because reinstalling clears them.

## Troubleshooting

- **Installation fails**. The dialog shows the error. Common causes include the following.
  - An error in `palmimo.toml`
  - Missing commits for `pyproject.toml` or `uv.lock`
  - Git credentials haven’t been registered for a private repository
- **The app stops immediately after launch**. Check **Logs** for the error. First, verify that `uv run python main.py` works locally.
- **For manifest details**, see [app-manifest.md](https://github.com/Jizai-inc/palmimo-devkit/blob/main/doc/reference/app-manifest.md).
