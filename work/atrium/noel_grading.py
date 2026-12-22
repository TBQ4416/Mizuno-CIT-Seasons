"""World-local Vibrant Visuals grading for the snowy plains in Star Lantern Town."""

COLD = 'color_grading/cold_color_grading.json'


def cold_grade():
    # The vanilla ice_plains client biome names this preset explicitly.
    # https://github.com/Mojang/bedrock-samples/blob/main/resource_pack/biomes/ice_plains.client_biome.json
    # https://github.com/Mojang/bedrock-samples/blob/main/resource_pack/color_grading/cold_color_grading.json
    # Keep vanilla temperature, gamma and tone mapping. Soften the original
    # 1.15 contrast and 1.05 saturation, then trim highlights above twice
    # average luminance without changing the light levels used by gameplay.
    return {
        'format_version': '1.21.90',
        'minecraft:color_grading_settings': {
            'description': {'identifier': 'minecraft:cold_color_grading'},
            'color_grading': {
                'midtones': {
                    'contrast': [1.07] * 3,
                    'gain': [1.0] * 3,
                    'gamma': [2.2] * 3,
                    'offset': [0.0] * 3,
                    'saturation': [1.01] * 3,
                },
                'temperature': {
                    'enabled': True, 'temperature': 10000, 'type': 'color_temperature',
                },
                'highlights': {
                    'enabled': True, 'highlightsMin': 2.0, 'gain': [.96] * 3,
                },
            },
        },
    }
