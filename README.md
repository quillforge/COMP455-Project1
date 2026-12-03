# COMP-455 Group 1 Project


This program uses Plotly and Pytest. Both can be installed using command: 

```cmd
    pip install -r requirements.txt
```

### To run program:

```cmd
    cd ./src
    python main.py
```
The script will read the file and produce the Sankey diagram 
showing inter-network traffic flow. 

Inside main.py there are several variables that control outcoming result:

- `PATH` - a string variable, that controls which file will read and process

```python
    PATH = "../08_network_flows.csv"
```

- `LINKS` - array of tuples, link pairs from-to for the Sankey diagram, 
the numbers are the index values of columns in file

```python
     LINKS = [
            (2, 4),  # source_ip -> protocol
            (4, 5),  # protocol -> destination_port
            (5, 3),  # destination_port -> destination_ip
        ]
```

- `COUNTER_KEY` - index of the column in file used to calculate 
the weight (width) of the link. 
If column index is higher than `COLUMNS_IN_FILE - 1` calculated value for column will be set to 1


```python
   COUNTER_KEY = 6  # bytes_transferred
```

- `COLUMNS_IN_FILE` - amount of columns in file. Used for validation. 
Line is skipped if it has fewer values if specified here. Seven columns in given dataset:

```python
    COLUMNS_IN_FILE = 7
```


 - `SKIP_HEADER` - value of from the first column of the file header, 
used to identify and skip header line

```python
    SKIP_HEADER = "flow_id"
```

- `FILTERS` - filter rows by passing column index and value to keep, passing multiple pairs works as logical AND

```python
 FILTERS = [
    (5, "53") # (column_index, value) - keep only lines where column 5 has value "53"
]

```


### To run test suite:

```cmd
    cd ./src
    python -m pytest ./tests
```

### Known bugs and issues: 

Sometimes Plotly opens the diagram page, but it appears as all white blank page. 
Click with mouse on the page makes diagram visible. 
This issue appears randomly and so far was observed only on one of 3 displays connected to the same PC 
while never observed on two others.