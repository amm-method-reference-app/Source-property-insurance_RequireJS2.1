"""RequireJS needs no build to run: index.html loads the AMD modules with the real require.js 2.1.22 (vendored). Nothing is emulated here;
the r.js optimizer (build.js) is NOT run."""
DESCRIPTION = 'none (modules are loaded by the real require.js in the browser; r.js optimizer not run)'
NOOP_OK = True


def build(root):
    return True


def clean(root):
    pass
