"""Which PC-1211 implementation the tools and tests run: the test lists,
the programs and the machine tests are this repository's, and any
implementation is run through them.

    PC1211_IMPL=reference      the Python reference, basic/reference.py
                               (the default)
    PC1211_IMPL=c              the C version, c/pc1211_c.py
    PC1211_IMPL=PATH.py        an implementation living elsewhere, named
                               by its file: pc1211-portal's impl8085.py

An implementation is a module with:

    name       a short name, for messages
    Basic      a class with reference.Basic's interface: new, enter,
               command, load_program, keys, budget, mode, plen, ram
    Machine    a class with the machine interface that
               machine/test_machine.py describes, or None
    Numbers    a class with math/reference.py's number operations (as
               math/test_numbers.py uses them), and Err, if it has one
"""
import importlib.util
import os
import types

HERE = os.path.dirname(os.path.abspath(__file__))


def _module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load(spec=None):
    """The implementation spec names, or PC1211_IMPL, or the reference."""
    spec = spec or os.environ.get('PC1211_IMPL') or 'reference'
    if spec == 'reference':
        ref = _module(os.path.join(HERE, 'reference.py'), 'basic_reference')
        return types.SimpleNamespace(name='reference', Basic=ref.Basic,
                                     Machine=None)
    if spec == 'c':
        return _module(os.path.join(HERE, '..', 'c', 'pc1211_c.py'),
                       'pc1211_c')
    if spec.endswith('.py') and os.path.exists(spec):
        return _module(os.path.abspath(spec), 'pc1211_impl')
    raise SystemExit('PC1211_IMPL: %r is neither "reference", "c" nor a '
                     '.py file' % spec)
