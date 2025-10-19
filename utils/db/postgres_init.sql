-- Enable the uuid-ossp extension for generating UUIDs if needed
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Nodes Table
CREATE TABLE nodes (
    id SERIAL PRIMARY KEY,
    host VARCHAR(255) NOT NULL,
    systemdescription TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Interfaces Table
CREATE TABLE interfaces (
    id SERIAL PRIMARY KEY,
    node_id INTEGER,
    adminstatus BOOLEAN,
    operationalstatus BOOLEAN,
    interface_index INTEGER,
    interface VARCHAR(255),
    ip VARCHAR(255),
    mac_address TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (node_id) REFERENCES nodes(id) ON DELETE SET NULL
);

-- Connections Table
CREATE TABLE connections (
    id SERIAL PRIMARY KEY,
    ip1 VARCHAR(255) NOT NULL,
    ip2 VARCHAR(255) NOT NULL,
    "type" TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Syslog Table
CREATE TABLE syslog (
    id SERIAL PRIMARY KEY,
    recv_date TIMESTAMP,
    occur_date TIMESTAMP,
    ip VARCHAR(255),
    system VARCHAR(255),
    severity VARCHAR(100),
    "event" VARCHAR(255),
    message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Netflow Table
CREATE TABLE netflow (
    id SERIAL PRIMARY KEY,
    date_first_seen TIMESTAMP,
    src_port INTEGER,
    dst_port INTEGER,
    x_src_port INTEGER,
    x_dst_port INTEGER,
    in_bytes BIGINT,
    out_bytes BIGINT,
    x_dst_ip VARCHAR(255),
    "event" VARCHAR(255),
    xevent VARCHAR(255),
    proto VARCHAR(100),
    src_ip VARCHAR(255),
    x_src_ip VARCHAR(255),
    dst_ip VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Metrics Table
CREATE TABLE metrics (
    id SERIAL PRIMARY KEY,
    node_id INTEGER NOT NULL,
    uptime BIGINT NOT NULL,
    ifinoctets BIGINT,
    ifinucastpkts BIGINT,
    ifinnucastpkts BIGINT,
    ifindiscards BIGINT,
    ifinerrors BIGINT,
    ifinunknownprotos BIGINT,
    ifoutoctets BIGINT,
    ifoutucastpkts BIGINT,
    ifoutnucastpkts BIGINT,
    ifoutdiscards BIGINT,
    ifouterrors BIGINT,
    ifinmulticastpkts BIGINT,
    ifinbroadcastpkts BIGINT,
    ifoutmulticastpkts BIGINT,
    ifoutbroadcastpkts BIGINT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (node_id) REFERENCES nodes(id)
);

-- Status Table
CREATE TABLE status (
    id SERIAL PRIMARY KEY,
    node_id INTEGER,
    status VARCHAR(255) NOT NULL,
    message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (node_id) REFERENCES nodes(id) ON DELETE SET NULL
);

-- Version Table
CREATE TABLE version_data (
    id SERIAL PRIMARY KEY,
    nodes INTEGER[],
    interfaces INTEGER[],
    connections INTEGER[],
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);