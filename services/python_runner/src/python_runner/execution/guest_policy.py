"""Submission compatibility policy, executed inside the guest."""

import ast
import builtins
from types import SimpleNamespace


MODULE_EXPORTS = {
    'bisect': 'bisect bisect_left bisect_right insort insort_left insort_right',
    'collections': 'Counter defaultdict deque OrderedDict namedtuple',
    'decimal': 'Decimal localcontext getcontext',
    'fractions': 'Fraction',
    'functools': 'cache lru_cache partial reduce total_ordering cmp_to_key',
    'heapq': 'heapify heappop heappush heappushpop heapreplace merge nlargest nsmallest',
    'itertools': (
        'accumulate batched chain combinations combinations_with_replacement compress count cycle '
        'dropwhile filterfalse groupby islice pairwise permutations product repeat starmap takewhile tee zip_longest'
    ),
    'math': (
        'acos acosh asin asinh atan atan2 atanh cbrt ceil comb copysign cos cosh degrees dist e erf erfc '
        'exp exp2 expm1 fabs factorial floor fma fmod frexp fsum gamma gcd hypot inf isclose isfinite isinf '
        'isnan isqrt lcm ldexp lgamma log log10 log1p log2 modf nan nextafter perm pi pow prod radians '
        'remainder sin sinh sqrt sumprod tan tanh tau trunc ulp'
    ),
    'operator': (
        'abs add and_ concat contains countOf eq floordiv ge gt index indexOf invert itemgetter le length_hint '
        'lshift lt matmul mod mul ne neg not_ or_ pos pow rshift sub truediv truth xor'
    ),
    're': 'compile escape findall finditer fullmatch match search split sub subn A ASCII I IGNORECASE M MULTILINE S DOTALL X VERBOSE',
    'statistics': (
        'mean fmean geometric_mean harmonic_mean median median_low median_high median_grouped mode multimode '
        'quantiles pstdev pvariance stdev variance covariance correlation linear_regression'
    ),
    'string': 'ascii_letters ascii_lowercase ascii_uppercase capwords digits hexdigits octdigits punctuation whitespace',
}
DENIED_BUILTINS = frozenset({
    'breakpoint', 'compile', 'delattr', 'dir', 'eval', 'exec', 'getattr', 'globals',
    'help', 'locals', 'open', 'setattr', 'vars',
})


class SubmissionPolicyError(Exception):
    pass


def permitted_import(name, globals=None, locals=None, fromlist=(), level=0):
    exports = MODULE_EXPORTS.get(name)
    if level or exports is None:
        raise ImportError('Импорт этого модуля запрещён')
    members = exports.split()
    if any(member not in members for member in (fromlist or ())):
        raise ImportError('Импорт этого объекта из модуля запрещён')
    module = builtins.__import__(name)
    return SimpleNamespace(**{member: getattr(module, member) for member in members})


def compile_submission(source):
    tree = ast.parse(source, filename='<submission>')
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if any(alias.name not in MODULE_EXPORTS for alias in node.names):
                raise SubmissionPolicyError
        elif isinstance(node, ast.ImportFrom):
            exports = MODULE_EXPORTS.get(node.module)
            if node.level or exports is None:
                raise SubmissionPolicyError
            if any(alias.name not in exports.split() for alias in node.names):
                raise SubmissionPolicyError
        elif isinstance(node, ast.Name):
            if node.id in DENIED_BUILTINS or node.id.startswith('__'):
                raise SubmissionPolicyError
        elif isinstance(node, ast.Attribute) and node.attr.startswith('__'):
            raise SubmissionPolicyError
    return compile(tree, '<submission>', 'exec')


def submission_namespace():
    allowed = {
        name: value for name, value in vars(builtins).items()
        if name not in DENIED_BUILTINS and (not name.startswith('_') or name == '__build_class__')
    }
    allowed['__import__'] = permitted_import
    return {'__name__': '__main__', '__builtins__': allowed}
