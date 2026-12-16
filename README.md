# Android Emulator — build linux-aarch64 (cross-compile no GitHub Actions)

Cross-compila o emulador do AOSP (`external/qemu`, branch `emu-master-dev`)
para hosts **linux-aarch64**, usando o runner x64 do GitHub Actions
(ubuntu-22.04 + `crossbuild-essential-arm64`). O próprio build system do
emulador suporta esse caminho: `cmake.py --target linux_aarch64` com
`is_crosscompile() == true`, usando o cross-gcc do sistema
(`/usr/bin/aarch64-linux-gnu-*`) — ver
`android/scripts/unix/gen-android-sdk-toolchain.sh`
(`prepare_build_for_linux_aarch64`).

## Como usar

1. Dê push deste repo no GitHub e dispare o workflow
   **Cross-compile Android Emulator (linux-aarch64)** (`workflow_dispatch`).
   Build completo demora algo entre 1,5 h e 4 h (limite do job: 5,8 h).
2. Baixe o artifact `emulator-linux-aarch64` na página do run.
3. Extraia junto a um Android SDK (o binário espera `platform-tools/` e
   imagens de sistema por perto):

   ```bash
   tar xzf emulator-linux-aarch64.tar.gz -C "$ANDROID_HOME/emulator"
   ```

   Ou, sem SDK, extraia num diretório e aponte `ANDROID_SDK_ROOT` para ele.

## Rodando sem KVM (ex.: celular/proot/chroot)

O emulador roda em modo puro TCG, sem aceleração:

```bash
export ANDROID_SDK_ROOT=/caminho/do/sdk
"$ANDROID_SDK_ROOT/emulator/emulator" -avd api15 \
    -no-accel -no-window -gpu off -memory 1024
```

- `-no-accel` desliga a exigência de KVM.
- `-no-window -gpu off` para ambiente sem X11/OpenGL; para testar em
  tela, use `termux-x11`/VNC e remova `-no-window` (mantenha
  `-gpu swiftshader_indirect`).
- Imagem sugerida (API 15 = Android 4.0.4, armeabi-v7a):
  `sdkmanager "system-images;android-15;default;armeabi-v7a"` — baixe as
  ferramentas de linha de comando do SDK com um JDK 17.

## Notas

- API 15 é imagem **ARM 32-bit**; num host aarch64 ela roda via tradução
  TCG (sem KVM = lento, mas ICS é leve).
- Se o emulador do master não bootar imagem tão antiga, pinar uma
  versão mais velha do emulador (ex.: 30.x) no workflow.
- O runner não tem KVM, então o CI só valida a **compilação**; o boot
  tem que ser testado na máquina alvo.
- Espaço: o `repo sync --depth=1` é pesado (dezenas de GB); o workflow
  limpa dotnet/Android SDK/CodeQL do runner antes.
