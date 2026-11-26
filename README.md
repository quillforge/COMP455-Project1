# COMP-455 Group 1 Project


This program uses Plotly library that can be installed by: 

```cmd
    pip install -r requirements.txt
```

To run:

```cmd
    python main.py
```
The script will read the file and produce the Sankey diagram 
showing inter-network traffic flow. 

Inside main.py there are several variables that control outcoming result:

- `path` - a string variable, that controls which program 
will read and process

```python
    path = "08_network_flows.csv"
```
- `links` - array of tuples, link pairs from-to for the Sankey diagram, 
the numbers are the index values of columns in file

```python
     links = [
            (2, 4),  # source_ip -> protocol
            (4, 5),  # protocol -> destination_port
            (5, 3),  # destination_port -> destination_ip
        ]
```

- `counter_key` - index of the column in file used to calculate 
the weight (width) of the link. 
If column index is higher than `columns_in_file - 1` or its value is not numeric, 
calculated value for column will be set to 1


```python
   counter_key = 6  # bytes_transferred
```

- `columns_in_file` - amount of columns in file. Used for validation. 
Line is skipped if it has fewer values if specified here. Seven columns in given dataset:

```python
    columns_in_file = 7
```


 - `skip_header` - value of from the first column of the file header, 
used to identify and skip header line

```python
    skip_header = "flow_id"
```