import argparse
from dataclasses import dataclass


@dataclass
class Point:
    pixel: int
    offset_x: int
    offset_y: int
    offset_z: int


@dataclass
class Pixel:
    num: int
    x: int
    y: int
    z: int


BYTE_ORDER = '\ufeff'


def parse(input_file):

    print('Generating model')

    pixels = []
    with open(input_file, encoding="utf-8") as data:
        num = 1
        for line in data:
            if line[0] == BYTE_ORDER:
                line = line[1:]
            coords = line.strip().split(',')
            pixels.append(Pixel(num, int(coords[0]), int(coords[1]), int(coords[2])))
            num += 1

    return (pixels, )


def parse_relative(input_file):

    print('Generating model')

    def convert_offset(offset):
        if offset == '':
            return 0

        return int(offset)

    points = []
    origin_point = None

    with open(input_file, encoding="utf-8") as data:
        pixel = 1
        for line in data:
            if line[0] == BYTE_ORDER:
                line = line[1:]
            offsets = line.strip().split(',')
            point = Point(pixel, convert_offset(offsets[0]), convert_offset(offsets[1]), convert_offset(offsets[2]))
            if point.offset_x == 0 and point.offset_y == 0 and point.offset_z == 0:
                origin_point = point
            points.append(point)
            pixel += 1

    if origin_point is None:
        raise RuntimeError('Origin point not found')

    print(f'Origin point found: {origin_point.pixel}')

    cur_pixel = Pixel(origin_point.pixel, 0, 0, 0)
    lowest_x = lowest_y = lowest_z = 0

    pixels = [cur_pixel]

    def create_pixel(i):
        nonlocal cur_pixel
        nonlocal lowest_x, lowest_y, lowest_z

        cur_point = points[i]
        cur_pixel = Pixel(points[i].pixel, cur_pixel.x + cur_point.offset_x, cur_pixel.y + cur_point.offset_y,
                          cur_pixel.z + cur_point.offset_z)

        lowest_x = min(cur_pixel.x, lowest_x)
        lowest_y = min(cur_pixel.y, lowest_y)
        lowest_z = min(cur_pixel.z, lowest_z)

        pixels.append(cur_pixel)

    for i in range(origin_point.pixel - 2, -1, -1):
        create_pixel(i)

    cur_pixel = Pixel(origin_point.pixel, 0, 0, 0)

    for i in range(origin_point.pixel, len(points)):
        create_pixel(i)

    return (pixels, -lowest_x, -lowest_y, -lowest_z)


def generate_model(model_name, output_file, pixels, delta_x=0, delta_y=0, delta_z=0):
    max_x = 0
    max_y = 0
    max_z = 0

    pixel_map = {}

    for pixel in pixels:
        pixel.x += delta_x
        pixel.y += delta_y
        pixel.z += delta_z

        pixel_map[(pixel.x, pixel.y, pixel.z)] = pixel.num

        max_x = max(max_x, pixel.x)
        max_y = max(max_y, pixel.y)
        max_z = max(max_z, pixel.z)

    def pixel_sort(p):
        return p.num

    pixels.sort(key=pixel_sort)

    # order her is y (column) first, then row
    model_compressed = ';'.join([f'{p.num},{p.y},{p.x},{p.z}' for p in pixels])

    layers = []
    for z in range(max_z + 1):
        lines = []
        for y in range(max_y + 1):
            line_points = []
            for x in range(max_x + 1):
                p = pixel_map.get((x, y, z))
                if p is None:
                    line_points.append('')
                else:
                    line_points.append(str(p))
            lines.append(','.join(line_points))
        layers.append(';'.join(lines))

    custom_model = '|'.join(layers)

    output_file += '.xmodel'
    print(f'Writing into {output_file}')
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        f.write(f'''<custommodel
    name="{model_name}"
    parm1="{max_x+1}"
    parm2="{max_y+1}"
    Depth="{max_z+1}"
    StringType="RGB Nodes"
    Transparency="0"
    PixelSize="5"
    ModelBrightness="0"
    Antialias="1"
    StrandNames=""
    NodeNames=""
    LayoutGroup="Default"
    CustomModelCompressed="{model_compressed}"
    CustomModel="{custom_model}"
    SourceVersion="2025.10.2">
''')
        f.write('</custommodel>\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='XLights Model Generator')
    parser.add_argument('--modelName', required=True, dest='model_name', help='Model name')
    parser.add_argument('--inputFile', required=True, dest='input_file', help='CSV with coordinates (X,Y,Z)')
    parser.add_argument('--outputFile', required=True, dest='output_file', help='Result xmodel file')
    parser.add_argument('--relative', action='store_true', help='Set if coordinates are relative')

    args = parser.parse_args()

    if args.relative:
        pixel_data = parse_relative(args.input_file)
    else:
        pixel_data = parse(args.input_file)

    generate_model(args.model_name, args.output_file, *pixel_data)
