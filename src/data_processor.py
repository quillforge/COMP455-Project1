import csv
import math
import multiprocessing
import os


#################################################
def make_chunks(path, n):
    file_size = os.path.getsize(path)

    chunk_size = math.floor(file_size / n) + 1

    chunks = []
    for i in range(0, file_size, chunk_size):
        chunks.append((i, min(i + chunk_size, file_size)))

    return chunks


#################################################

def map_and_combine(file_path, chunk_start, chunk_end, links, columns_in_file, counter_key, skip_header = None, filters = None):
    map = {}

    counter_key = int(counter_key)
    columns_in_file = int(columns_in_file)

    with open(file_path, 'rb') as file:
        if chunk_start:
            file.seek(chunk_start - 1)
            file.readline()  # this line was read by previous process

        while file.tell() < chunk_end:
            line = file.readline()

            if not line:
                break

            # we have a line to process
            line = line.decode("utf-8")
            data = next(csv.reader([line]))

            if len(data) < columns_in_file:
                # skip lines that missing data
                continue

            if skip_header and data[0] == skip_header:
                # skip headers
                continue

            if filters and not row_matches_filter(data, filters):
                continue


            if counter_key > columns_in_file - 1:
                count_value = 1
            elif data[counter_key].strip() == "" or not data[counter_key].isnumeric():
                continue
            else:
                count_value = float(data[counter_key])

            for link_from, link_to in links:
                link_from = int(link_from)
                link_to = int(link_to)

                if link_from >= len(data) or data[link_from].strip() == "":
                    continue

                if link_to >= len(data) or data[link_to].strip() == "":
                    continue

                if (data[link_from], data[link_to]) not in map:
                    map[(data[link_from], data[link_to])] = 0



                map[(data[link_from], data[link_to])] += count_value

    return map

#################################################
def row_matches_filter(data, filters):
    for (column, value) in filters:
        if column >= len(data):
            return False
        if data[column].strip() == "":
            return False
        if data[column] != value:
            return False

    return True

#################################################

def data_reduce(data):
    totals = {}

    for datum in data:
        for key, value in datum.items():  # key: (from, to), value: bytes
            if key not in totals:
                totals[key] = 0
            totals[key] += value

    return totals


#################################################

def parse(path, links, columns_in_file, counter_key, skip_header = None, filters = None, chunks=0):
    if chunks > 0:
        chunks = make_chunks(path, int(chunks))
    else:
        chunks = make_chunks(path, os.cpu_count())

    pool_args = []
    for chunk in chunks:
        pool_args.append((path, chunk[0], chunk[1], links, columns_in_file, counter_key, skip_header, filters))

    # use parallel processing
    with multiprocessing.Pool(processes=os.cpu_count()) as pool:
        results = pool.starmap(map_and_combine, pool_args)

    totals = data_reduce(results)

    return totals
