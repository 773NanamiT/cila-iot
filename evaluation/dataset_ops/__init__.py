def split_all(*args, **kwargs):
    from .splitter import split_all as _split
    return _split(*args, **kwargs)


def normalize_results_csvs(*args, **kwargs):
    from .formatter import normalize_results_csvs as _norm
    return _norm(*args, **kwargs)


def normalize_yaml_quotes(*args, **kwargs):
    from .quote_normalizer import normalize_yaml_quotes as _norm_yaml
    return _norm_yaml(*args, **kwargs)


__all__ = ["split_all", "normalize_results_csvs", "normalize_yaml_quotes"]
