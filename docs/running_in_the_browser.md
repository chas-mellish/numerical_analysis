# Running the programs in your browser

This guide starts each chapter's program from the command line and uses it as a web page. The
page runs on your own computer: a small server in the terminal does the calculations, and the
browser shows the form, results, charts and sources.

## In short

From the folder that holds the `Makefile`:

```sh
make sync                       # first time, and after each update
make serve                      # opens the list of programs in your browser
make serve PROGRAM=ch05_p01     # or opens one program directly
```

Leave the terminal open while you use the page. Press **Ctrl+C** in it to stop the server.

## First-time setup

1. **Install the tools.** You need `git`, `make` and
   [uv](https://docs.astral.sh/uv/getting-started/installation/). uv installs the right Python
   for you.

2. **Download the project** and go into its folder. `numerical_analysis_app` is only the folder
   name used here; choose another if you like.

   ```sh
   cd ~/Projects
   git clone https://github.com/chas-mellish/numerical_analysis.git numerical_analysis_app
   cd numerical_analysis_app
   ```

3. **Install the Python packages**:

   ```sh
   make sync
   ```

4. **Build the Fortran programs** (optional). Without this step every program still runs in
   Python, and the Fortran choices on the page are greyed out. It needs gfortran 16 and `fpm`,
   the Fortran build tool:

   ```sh
   uv tool install fpm==0.13.0
   make build-fortran
   ```

## Open a program

Run one of these from the project folder. Each starts the server and opens that program's page.

| Chapter | Program | Command |
|---|---|---|
| 1 | Interval halving (bisection) | `make serve PROGRAM=ch01_p01` |
| 1 | Bairstow quadratic factors | `make serve PROGRAM=ch01_p02` |
| 3 | Simpson's 1/3 rule | `make serve PROGRAM=ch03_p01` |
| 3 | Romberg integration | `make serve PROGRAM=ch03_p02` |
| 4 | Derivatives by central differences | `make serve PROGRAM=ch04_p01` |
| 5 | Formulas by undetermined coefficients | `make serve PROGRAM=ch05_p01` |
| not confirmed | Lagrangian interpolation | `make serve PROGRAM=lagrange_interpolation` |

One server serves every program, so you only need one `make serve` at a time. To change program,
click **All programs** at the top of the page.

To print the current list of programs in the terminal:

```sh
uv --directory python run gerald-na catalog list
```

## Use the page

1. The form opens filled in with the starting data (the book's data card for chapters 1 to 4).
   Click **Run** to see the result.
2. Change any value and click **Run** again. **Reset to book data card** puts the first values
   back.
3. Choose Python, Fortran, or a comparison of the two.

The README describes every part of the page in
[Using the web interface](../README.md#using-the-web-interface).

## Stop, restart and update

* **Stop:** press **Ctrl+C** in the terminal. Closing the browser tab does not stop the server.
* **Restart:** run `make serve` again.
* **Update to the latest version:** stop the server, then run

  ```sh
  git pull
  make sync
  make build-fortran     # only if you use the Fortran programs
  ```

  `git pull` downloads the changes. `make sync` only installs the Python packages; it does not
  download anything from the project's GitHub page.

## Other ways to start it

| What you want | Command |
|---|---|
| Start without opening a browser | `make serve OPEN=no` |
| Use another port | `GERALD_NA_PORT=9000 make serve` |
| Start without `make` | `uv --directory python run gerald-na serve --open` |
| The same, on one program's page | `uv --directory python run gerald-na serve --open ch05_p01` |
| Print a result in the terminal, with no browser | `uv --directory python run gerald-na run ch05_p01` |

## If something goes wrong

| What you see | What to do |
|---|---|
| `No rule to make target 'sync'` (or `'serve'`) | You are not in the project folder. Use `cd` to go to the one that contains `Makefile`. |
| `uv: command not found` | Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then open a new terminal. |
| `fpm: command not found` | Run `uv tool install fpm==0.13.0`. If it is still not found, run `uv tool update-shell` and open a new terminal. You can also skip Fortran. |
| `port 8000 is already in use` | The server is probably running in another terminal. Open <http://127.0.0.1:8000>, or stop that server, or use another port as shown above. |
| No browser opens | Type the address printed in the terminal, normally <http://127.0.0.1:8000>, into your browser. This is expected over SSH and in Docker. |
| The browser cannot connect | The server has stopped. Run `make serve` again and leave that terminal open. |
| `make: *** [Makefile:...: serve] Error 130` after Ctrl+C | Nothing is wrong. That is how `make` reports that you stopped the server. |
| `unknown program` | Check the program id against the table above. |
