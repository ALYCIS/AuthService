from dataclasses import asdict, dataclass


@dataclass
class AbstractModel:

    def to_dict(self):
        return {k:v for k, v in asdict(self).items()}
