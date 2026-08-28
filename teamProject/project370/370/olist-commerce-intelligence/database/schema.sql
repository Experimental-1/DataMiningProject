PRAGMA foreign_keys = ON;

CREATE TABLE Dim_Date (
    DateKey INTEGER PRIMARY KEY,
    FullDate TEXT NOT NULL UNIQUE,
    Year INTEGER NOT NULL,
    Quarter INTEGER NOT NULL,
    Month INTEGER NOT NULL,
    MonthName TEXT NOT NULL,
    Day INTEGER NOT NULL,
    DayName TEXT NOT NULL
);

CREATE TABLE Dim_Customer (
    CustomerKey INTEGER PRIMARY KEY,
    CustomerID TEXT NOT NULL UNIQUE,
    CustomerUniqueID TEXT NOT NULL,
    ZipCodePrefix TEXT,
    City TEXT,
    State TEXT
);

CREATE TABLE Dim_Product (
    ProductKey INTEGER PRIMARY KEY,
    ProductID TEXT NOT NULL UNIQUE
);

CREATE TABLE Dim_Seller (
    SellerKey INTEGER PRIMARY KEY,
    SellerID TEXT NOT NULL UNIQUE
);

CREATE TABLE Fact_Sales (
    SalesKey INTEGER PRIMARY KEY,
    OrderID TEXT NOT NULL,
    OrderItemID INTEGER NOT NULL,
    DateKey INTEGER NOT NULL,
    CustomerKey INTEGER NOT NULL,
    ProductKey INTEGER NOT NULL,
    SellerKey INTEGER NOT NULL,
    Price REAL NOT NULL CHECK (Price >= 0),
    FreightValue REAL NOT NULL CHECK (FreightValue >= 0),
    ItemTotal REAL NOT NULL CHECK (ItemTotal >= 0),
    DeliveryDays REAL,
    UNIQUE (OrderID, OrderItemID),
    FOREIGN KEY (DateKey) REFERENCES Dim_Date(DateKey),
    FOREIGN KEY (CustomerKey) REFERENCES Dim_Customer(CustomerKey),
    FOREIGN KEY (ProductKey) REFERENCES Dim_Product(ProductKey),
    FOREIGN KEY (SellerKey) REFERENCES Dim_Seller(SellerKey)
);

CREATE INDEX idx_fact_sales_date ON Fact_Sales(DateKey);
CREATE INDEX idx_fact_sales_customer ON Fact_Sales(CustomerKey);
CREATE INDEX idx_fact_sales_product ON Fact_Sales(ProductKey);
CREATE INDEX idx_fact_sales_seller ON Fact_Sales(SellerKey);
CREATE INDEX idx_fact_sales_order ON Fact_Sales(OrderID);

