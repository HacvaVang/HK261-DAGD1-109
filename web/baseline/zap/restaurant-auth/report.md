# ZAP Scanning Report

ZAP by [Checkmarx](https://checkmarx.com/).


## Summary of Alerts

| Risk Level | Number of Alerts |
| --- | --- |
| High | 1 |
| Medium | 0 |
| Low | 7 |
| Informational | 3 |




## Insights

| Level | Reason | Site | Description | Statistic |
| --- | --- | --- | --- | --- |
| Medium | Exceeded High | http://restaurant:8091 | Percentage of responses with status code 4xx | 62 % |
| Low | Warning |  | ZAP warnings logged - see the zap.log file for details | 30    |
| Info | Informational | http://restaurant:8091 | Percentage of responses with status code 2xx | 6 % |
| Info | Exceeded Low | http://restaurant:8091 | Percentage of responses with status code 5xx | 30 % |
| Info | Informational | http://restaurant:8091 | Percentage of endpoints with content type application/json | 87 % |
| Info | Informational | http://restaurant:8091 | Percentage of endpoints with content type text/html | 1 % |
| Info | Informational | http://restaurant:8091 | Percentage of endpoints with content type text/plain | 11 % |
| Info | Informational | http://restaurant:8091 | Percentage of endpoints with method DELETE | 3 % |
| Info | Informational | http://restaurant:8091 | Percentage of endpoints with method GET | 52 % |
| Info | Informational | http://restaurant:8091 | Percentage of endpoints with method PATCH | 3 % |
| Info | Informational | http://restaurant:8091 | Percentage of endpoints with method POST | 28 % |
| Info | Informational | http://restaurant:8091 | Percentage of endpoints with method PUT | 12 % |
| Info | Informational | http://restaurant:8091 | Count of total endpoints | 63    |
| Info | Informational | http://restaurant:8091 | Percentage of slow responses | 2 % |







## Alerts

| Name | Risk Level | Number of Instances |
| --- | --- | --- |
| SQL Injection | High | 3 |
| A Server Error response code was returned by the server | Low | 14 |
| Application Error Disclosure | Low | 2 |
| Cross-Origin-Resource-Policy Header Missing or Invalid | Low | Systemic |
| Information Disclosure - Debug Error Messages | Low | 2 |
| Server Leaks Information via "X-Powered-By" HTTP Response Header Field(s) | Low | 1 |
| Unexpected Content-Type was returned | Low | 2 |
| X-Content-Type-Options Header Missing | Low | Systemic |
| A Client Error response code was returned by the server | Informational | 49 |
| Authentication Request Identified | Informational | 2 |
| Non-Storable Content | Informational | Systemic |




## Alert Detail



### [ SQL Injection ](https://www.zaproxy.org/docs/alerts/40018/)



##### High (Low)

### Description

SQL injection may be possible.

* URL: http://restaurant:8091/apply-referral
  * Node Name: `http://restaurant:8091/apply-referral ()({referral_code})`
  * Method: `POST`
  * Parameter: `referral_code`
  * Attack: `'(`
  * Evidence: `HTTP/1.1 500 Internal Server Error`
  * Other Info: ``
* URL: http://restaurant:8091/reset-password/new-password
  * Node Name: `http://restaurant:8091/reset-password/new-password ()({username,reset_password_code,new_password})`
  * Method: `POST`
  * Parameter: `username`
  * Attack: `"`
  * Evidence: `HTTP/1.1 500 Internal Server Error`
  * Other Info: ``
* URL: http://restaurant:8091/orders%3Fskip=0&limit=100+AND+1%253D1+--+
  * Node Name: `http://restaurant:8091/orders (limit,skip)`
  * Method: `GET`
  * Parameter: `limit`
  * Attack: `100 AND 1=1 -- `
  * Evidence: ``
  * Other Info: `The page results were successfully manipulated using the boolean conditions [100 AND 1=1 -- ] and [100 AND 1=2 -- ]
The parameter value being modified was stripped from the HTML output for the purposes of the comparison.
Data was returned for the original parameter.
The vulnerability was detected by successfully restricting the data originally returned, by manipulating the parameter.`


Instances: 3

### Solution

Do not trust client side input, even if there is client side validation in place.
In general, type check all data on the server side.
If the application uses JDBC, use PreparedStatement or CallableStatement, with parameters passed by '?'
If the application uses ASP, use ADO Command Objects with strong type checking and parameterized queries.
If database Stored Procedures can be used, use them.
Do *not* concatenate strings into queries in the stored procedure, or use 'exec', 'exec immediate', or equivalent functionality!
Do not create dynamic SQL queries using simple string concatenation.
Escape all data received from the client.
Apply an 'allow list' of allowed characters, or a 'deny list' of disallowed characters in user input.
Apply the principle of least privilege by using the least privileged database user possible.
In particular, avoid using the 'sa' or 'db-owner' database users. This does not eliminate SQL injection, but minimizes its impact.
Grant the minimum database access that is necessary for the application.

### Reference


* [ https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html ](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html)


#### CWE Id: [ 89 ](https://cwe.mitre.org/data/definitions/89.html)


#### WASC Id: 19

#### Source ID: 1

### [ A Server Error response code was returned by the server ](https://www.zaproxy.org/docs/alerts/100000/)



##### Low (High)

### Description

A response code of 500 was returned by the server.
This may indicate that the application is failing to handle unexpected input correctly.
Raised by the 'Alert on HTTP Response Code Error' script

* URL: http://restaurant:8091/admin/stats/disk%3Fparameters=Set-cookie%253A+Tamper%253D1434bf9f-88d7-434d-ae9c-333dc9590bc1
  * Node Name: `http://restaurant:8091/admin/stats/disk (parameters)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://restaurant:8091/orders%3Fskip=0&limit=www.google.com%253A80%252F
  * Node Name: `http://restaurant:8091/orders (limit,skip)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://restaurant:8091/profile
  * Node Name: `http://restaurant:8091/profile ()({first_name,last_name,phone_number})`
  * Method: `PATCH`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://restaurant:8091/profile/
  * Node Name: `http://restaurant:8091/profile/ ()({first_name,last_name,phone_number})`
  * Method: `PATCH`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://restaurant:8091/apply-referral
  * Node Name: `http://restaurant:8091/apply-referral ()({referral_code})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://restaurant:8091/orders
  * Node Name: `http://restaurant:8091/orders ()({delivery_address,phone_number,items:[{menu_item_id,quantity}],coupon_id})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://restaurant:8091/reset-password
  * Node Name: `http://restaurant:8091/reset-password ()({username})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://restaurant:8091/reset-password/
  * Node Name: `http://restaurant:8091/reset-password/ ()({username})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://restaurant:8091/reset-password/new-password
  * Node Name: `http://restaurant:8091/reset-password/new-password ()({username,reset_password_code,new_password})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://restaurant:8091/reset-password/new-password/
  * Node Name: `http://restaurant:8091/reset-password/new-password/ ()({username,reset_password_code,new_password})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://restaurant:8091/profile
  * Node Name: `http://restaurant:8091/profile ()({username,first_name,last_name,phone_number})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://restaurant:8091/profile/
  * Node Name: `http://restaurant:8091/profile/ ()({username,first_name,last_name,phone_number})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://restaurant:8091/users/update_role
  * Node Name: `http://restaurant:8091/users/update_role ()({username,role})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://restaurant:8091/users/update_role/
  * Node Name: `http://restaurant:8091/users/update_role/ ()({username,role})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``


Instances: 14

### Solution



### Reference



#### CWE Id: [ 388 ](https://cwe.mitre.org/data/definitions/388.html)


#### WASC Id: 20

#### Source ID: 4

### [ Application Error Disclosure ](https://www.zaproxy.org/docs/alerts/90022/)



##### Low (Medium)

### Description

This page contains an error/warning message that may disclose sensitive information like the location of the file that produced the unhandled exception. This information can be used to launch further attacks against the web application. The alert could be a false positive if the error message is found inside a documentation page.

* URL: http://restaurant:8091/profile
  * Node Name: `http://restaurant:8091/profile ()({first_name,last_name,phone_number})`
  * Method: `PATCH`
  * Parameter: ``
  * Attack: ``
  * Evidence: `HTTP/1.1 500 Internal Server Error`
  * Other Info: ``
* URL: http://restaurant:8091/users/update_role
  * Node Name: `http://restaurant:8091/users/update_role ()({username,role})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `HTTP/1.1 500 Internal Server Error`
  * Other Info: ``


Instances: 2

### Solution

Review the source code of this page. Implement custom error pages. Consider implementing a mechanism to provide a unique error reference/identifier to the client (browser) while logging the details on the server side and not exposing them to the user.

### Reference



#### CWE Id: [ 550 ](https://cwe.mitre.org/data/definitions/550.html)


#### WASC Id: 13

#### Source ID: 3

### [ Cross-Origin-Resource-Policy Header Missing or Invalid ](https://www.zaproxy.org/docs/alerts/90004/)



##### Low (Medium)

### Description

Cross-Origin-Resource-Policy header is an opt-in header designed to counter side-channels attacks like Spectre. Resource should be specifically set as shareable amongst different origins.

* URL: http://restaurant:8091/healthcheck
  * Node Name: `http://restaurant:8091/healthcheck`
  * Method: `GET`
  * Parameter: `Cross-Origin-Resource-Policy`
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://restaurant:8091/menu
  * Node Name: `http://restaurant:8091/menu`
  * Method: `GET`
  * Parameter: `Cross-Origin-Resource-Policy`
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://restaurant:8091/orders%3Fskip=0&limit=100
  * Node Name: `http://restaurant:8091/orders (limit,skip)`
  * Method: `GET`
  * Parameter: `Cross-Origin-Resource-Policy`
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://restaurant:8091/profile
  * Node Name: `http://restaurant:8091/profile`
  * Method: `GET`
  * Parameter: `Cross-Origin-Resource-Policy`
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://restaurant:8091/profile
  * Node Name: `http://restaurant:8091/profile ()({username,first_name,last_name,phone_number})`
  * Method: `PUT`
  * Parameter: `Cross-Origin-Resource-Policy`
  * Attack: ``
  * Evidence: ``
  * Other Info: ``

Instances: Systemic


### Solution

Ensure that the application/web server sets the Cross-Origin-Resource-Policy header appropriately, and that it sets the Cross-Origin-Resource-Policy header to 'same-origin' for all web pages.
'same-site' is considered as less secured and should be avoided.
If resources must be shared, set the header to 'cross-origin'.
If possible, ensure that the end user uses a standards-compliant and modern web browser that supports the Cross-Origin-Resource-Policy header (https://caniuse.com/mdn-http_headers_cross-origin-resource-policy).

### Reference


* [ https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Cross-Origin-Embedder-Policy ](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Cross-Origin-Embedder-Policy)


#### CWE Id: [ 693 ](https://cwe.mitre.org/data/definitions/693.html)


#### WASC Id: 14

#### Source ID: 3

### [ Information Disclosure - Debug Error Messages ](https://www.zaproxy.org/docs/alerts/10023/)



##### Low (Medium)

### Description

The response appeared to contain common error messages returned by platforms such as ASP.NET, and Web-servers such as IIS and Apache. You can configure the list of common debug messages.

* URL: http://restaurant:8091/profile
  * Node Name: `http://restaurant:8091/profile ()({first_name,last_name,phone_number})`
  * Method: `PATCH`
  * Parameter: ``
  * Attack: ``
  * Evidence: `Internal Server Error`
  * Other Info: ``
* URL: http://restaurant:8091/users/update_role
  * Node Name: `http://restaurant:8091/users/update_role ()({username,role})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `Internal Server Error`
  * Other Info: ``


Instances: 2

### Solution

Disable debugging messages before pushing to production.

### Reference



#### CWE Id: [ 1295 ](https://cwe.mitre.org/data/definitions/1295.html)


#### WASC Id: 13

#### Source ID: 3

### [ Server Leaks Information via "X-Powered-By" HTTP Response Header Field(s) ](https://www.zaproxy.org/docs/alerts/10037/)



##### Low (Medium)

### Description

The web/application server is leaking information via one or more "X-Powered-By" HTTP response headers. Access to such information may facilitate attackers identifying other frameworks/components your web application is reliant upon and the vulnerabilities such components may be subject to.

* URL: http://restaurant:8091/healthcheck
  * Node Name: `http://restaurant:8091/healthcheck`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `x-powered-by: Python 3.10, FastAPI ^0.103.0`
  * Other Info: ``


Instances: 1

### Solution

Ensure that your web server, application server, load balancer, etc. is configured to suppress "X-Powered-By" headers.

### Reference


* [ https://wstg.owasp.org/v4.2/4-Web_Application_Security_Testing/01-Information_Gathering/08-Fingerprint_Web_Application_Framework/ ](https://wstg.owasp.org/v4.2/4-Web_Application_Security_Testing/01-Information_Gathering/08-Fingerprint_Web_Application_Framework/)
* [ https://www.troyhunt.com/shhh-dont-let-your-response-headers/ ](https://www.troyhunt.com/shhh-dont-let-your-response-headers/)


#### CWE Id: [ 497 ](https://cwe.mitre.org/data/definitions/497.html)


#### WASC Id: 13

#### Source ID: 3

### [ Unexpected Content-Type was returned ](https://www.zaproxy.org/docs/alerts/100001/)



##### Low (High)

### Description

A Content-Type of text/html was returned by the server.
This is not one of the types expected to be returned by an API.
Raised by the 'Alert on Unexpected Content Types' script

* URL: http://restaurant:8091
  * Node Name: `http://restaurant:8091`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://restaurant:8091/
  * Node Name: `http://restaurant:8091/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``


Instances: 2

### Solution



### Reference




#### Source ID: 4

### [ X-Content-Type-Options Header Missing ](https://www.zaproxy.org/docs/alerts/10021/)



##### Low (Medium)

### Description

The Anti-MIME-Sniffing header X-Content-Type-Options was not set to 'nosniff'. This allows older versions of Internet Explorer and Chrome to perform MIME-sniffing on the response body, potentially causing the response body to be interpreted and displayed as a content type other than the declared content type. Current (early 2014) and legacy versions of Firefox will use the declared content type (if one is set), rather than performing MIME-sniffing.

* URL: http://restaurant:8091/healthcheck
  * Node Name: `http://restaurant:8091/healthcheck`
  * Method: `GET`
  * Parameter: `x-content-type-options`
  * Attack: ``
  * Evidence: ``
  * Other Info: `This issue still applies to error type pages (401, 403, 500, etc.) as those pages are often still affected by injection issues, in which case there is still concern for browsers sniffing pages away from their actual content type.
At "High" threshold this scan rule will not alert on client or server error responses.`
* URL: http://restaurant:8091/menu
  * Node Name: `http://restaurant:8091/menu`
  * Method: `GET`
  * Parameter: `x-content-type-options`
  * Attack: ``
  * Evidence: ``
  * Other Info: `This issue still applies to error type pages (401, 403, 500, etc.) as those pages are often still affected by injection issues, in which case there is still concern for browsers sniffing pages away from their actual content type.
At "High" threshold this scan rule will not alert on client or server error responses.`
* URL: http://restaurant:8091/orders%3Fskip=0&limit=100
  * Node Name: `http://restaurant:8091/orders (limit,skip)`
  * Method: `GET`
  * Parameter: `x-content-type-options`
  * Attack: ``
  * Evidence: ``
  * Other Info: `This issue still applies to error type pages (401, 403, 500, etc.) as those pages are often still affected by injection issues, in which case there is still concern for browsers sniffing pages away from their actual content type.
At "High" threshold this scan rule will not alert on client or server error responses.`
* URL: http://restaurant:8091/profile
  * Node Name: `http://restaurant:8091/profile`
  * Method: `GET`
  * Parameter: `x-content-type-options`
  * Attack: ``
  * Evidence: ``
  * Other Info: `This issue still applies to error type pages (401, 403, 500, etc.) as those pages are often still affected by injection issues, in which case there is still concern for browsers sniffing pages away from their actual content type.
At "High" threshold this scan rule will not alert on client or server error responses.`
* URL: http://restaurant:8091/profile
  * Node Name: `http://restaurant:8091/profile ()({username,first_name,last_name,phone_number})`
  * Method: `PUT`
  * Parameter: `x-content-type-options`
  * Attack: ``
  * Evidence: ``
  * Other Info: `This issue still applies to error type pages (401, 403, 500, etc.) as those pages are often still affected by injection issues, in which case there is still concern for browsers sniffing pages away from their actual content type.
At "High" threshold this scan rule will not alert on client or server error responses.`

Instances: Systemic


### Solution

Ensure that the application/web server sets the Content-Type header appropriately, and that it sets the X-Content-Type-Options header to 'nosniff' for all web pages.
If possible, ensure that the end user uses a standards-compliant and modern web browser that does not perform MIME-sniffing at all, or that can be directed by the web application/web server to not perform MIME-sniffing.

### Reference


* [ https://learn.microsoft.com/en-us/previous-versions/windows/internet-explorer/ie-developer/compatibility/gg622941(v=vs.85) ](https://learn.microsoft.com/en-us/previous-versions/windows/internet-explorer/ie-developer/compatibility/gg622941(v=vs.85))
* [ https://community.owasp.org/Security_Headers ](https://community.owasp.org/Security_Headers)


#### CWE Id: [ 693 ](https://cwe.mitre.org/data/definitions/693.html)


#### WASC Id: 15

#### Source ID: 3

### [ A Client Error response code was returned by the server ](https://www.zaproxy.org/docs/alerts/100000/)



##### Informational (High)

### Description

A response code of 422 was returned by the server.
This may indicate that the application is failing to handle unexpected input correctly.
Raised by the 'Alert on HTTP Response Code Error' script

* URL: http://restaurant:8091/menu/10
  * Node Name: `http://restaurant:8091/menu/10`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `409`
  * Other Info: ``
* URL: http://restaurant:8091/menu/10/
  * Node Name: `http://restaurant:8091/menu/10/`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `409`
  * Other Info: ``
* URL: http://restaurant:8091/1802406270572181967
  * Node Name: `http://restaurant:8091/1802406270572181967`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/actuator/health
  * Node Name: `http://restaurant:8091/actuator/health`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/admin
  * Node Name: `http://restaurant:8091/admin`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/admin/
  * Node Name: `http://restaurant:8091/admin/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/admin/3511488377982615134
  * Node Name: `http://restaurant:8091/admin/3511488377982615134`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/admin/stats
  * Node Name: `http://restaurant:8091/admin/stats`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/admin/stats/
  * Node Name: `http://restaurant:8091/admin/stats/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/admin/stats/1363115155963513710
  * Node Name: `http://restaurant:8091/admin/stats/1363115155963513710`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/admin/stats/disk
  * Node Name: `http://restaurant:8091/admin/stats/disk`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `403`
  * Other Info: ``
* URL: http://restaurant:8091/admin/stats/disk%3Fparameters=parameters
  * Node Name: `http://restaurant:8091/admin/stats/disk (parameters)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `403`
  * Other Info: ``
* URL: http://restaurant:8091/admin/stats/disk/
  * Node Name: `http://restaurant:8091/admin/stats/disk/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `403`
  * Other Info: ``
* URL: http://restaurant:8091/menu/1970562783765126989
  * Node Name: `http://restaurant:8091/menu/1970562783765126989`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `405`
  * Other Info: ``
* URL: http://restaurant:8091/orders%3Fskip=http%253A%252F%252Fwww.google.com%252F&limit=100
  * Node Name: `http://restaurant:8091/orders (limit,skip)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://restaurant:8091/orders/10
  * Node Name: `http://restaurant:8091/orders/10`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/orders/10/
  * Node Name: `http://restaurant:8091/orders/10/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/orders/1787462102587289075
  * Node Name: `http://restaurant:8091/orders/1787462102587289075`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/orders/status
  * Node Name: `http://restaurant:8091/orders/status`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://restaurant:8091/orders/status/
  * Node Name: `http://restaurant:8091/orders/status/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://restaurant:8091/orders/status/10
  * Node Name: `http://restaurant:8091/orders/status/10`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/orders/status/10/
  * Node Name: `http://restaurant:8091/orders/status/10/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/orders/status/8851700210167986358
  * Node Name: `http://restaurant:8091/orders/status/8851700210167986358`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/reset-password
  * Node Name: `http://restaurant:8091/reset-password`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `405`
  * Other Info: ``
* URL: http://restaurant:8091/reset-password/
  * Node Name: `http://restaurant:8091/reset-password/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `405`
  * Other Info: ``
* URL: http://restaurant:8091/reset-password/4208561821961034728
  * Node Name: `http://restaurant:8091/reset-password/4208561821961034728`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/users
  * Node Name: `http://restaurant:8091/users`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/users/
  * Node Name: `http://restaurant:8091/users/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/users/2300134599232376636
  * Node Name: `http://restaurant:8091/users/2300134599232376636`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/computeMetadata/v1/
  * Node Name: `http://restaurant:8091/computeMetadata/v1/ ()({referral_code})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/latest/meta-data/
  * Node Name: `http://restaurant:8091/latest/meta-data/ ()({referral_code})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/metadata/instance
  * Node Name: `http://restaurant:8091/metadata/instance ()({referral_code})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/metadata/v1
  * Node Name: `http://restaurant:8091/metadata/v1 ()({referral_code})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/opc/v1/instance/
  * Node Name: `http://restaurant:8091/opc/v1/instance/ ()({referral_code})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/opc/v2/instance/
  * Node Name: `http://restaurant:8091/opc/v2/instance/ ()({referral_code})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/openstack/latest/meta_data.json
  * Node Name: `http://restaurant:8091/openstack/latest/meta_data.json ()({referral_code})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/orders
  * Node Name: `http://restaurant:8091/orders ()({delivery_address,phone_number,items:[{menu_item_id,quantity}],coupon_id})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/orders
  * Node Name: `http://restaurant:8091/orders ()({delivery_address,phone_number,items:[{menu_item_id,quantity}],coupon_id})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://restaurant:8091/orders/
  * Node Name: `http://restaurant:8091/orders/ ()({delivery_address,phone_number,items:[{menu_item_id,quantity}],coupon_id})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://restaurant:8091/register
  * Node Name: `http://restaurant:8091/register ()({username,password,phone_number,first_name,last_name})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://restaurant:8091/register/
  * Node Name: `http://restaurant:8091/register/ ()({username,password,phone_number,first_name,last_name})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://restaurant:8091/reset-password
  * Node Name: `http://restaurant:8091/reset-password ()({username})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://restaurant:8091/reset-password/new-password
  * Node Name: `http://restaurant:8091/reset-password/new-password ()({username,reset_password_code,new_password})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://restaurant:8091/token
  * Node Name: `http://restaurant:8091/token ()(client_id,client_secret,grant_type,password,scope,username)`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://restaurant:8091/token/
  * Node Name: `http://restaurant:8091/token/ ()(client_id,client_secret,grant_type,password,scope,username)`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://restaurant:8091/menu
  * Node Name: `http://restaurant:8091/menu ()({"name":"ZAP","price":1.2,"category":"John Doe","image_url":"John Doe","description":Zaproxy alias impedit expedita quisquam pariatur exercitationem. Nemo rerum eveniet dolores rem quia dignissimos.})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://restaurant:8091/menu/
  * Node Name: `http://restaurant:8091/menu/ ()({"name":"ZAP","price":1.2,"category":"John Doe","image_url":"John Doe","description":Zaproxy alias impedit expedita quisquam pariatur exercitationem. Nemo rerum eveniet dolores rem quia dignissimos.})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://restaurant:8091/menu/10
  * Node Name: `http://restaurant:8091/menu/10 ()({"name":"ZAP","price":1.2,"category":"John Doe","image_url":"John Doe","description":Zaproxy alias impedit expedita quisquam pariatur exercitationem. Nemo rerum eveniet dolores rem quia dignissimos.})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://restaurant:8091/menu/10/
  * Node Name: `http://restaurant:8091/menu/10/ ()({"name":"ZAP","price":1.2,"category":"John Doe","image_url":"John Doe","description":Zaproxy alias impedit expedita quisquam pariatur exercitationem. Nemo rerum eveniet dolores rem quia dignissimos.})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``


Instances: 49

### Solution



### Reference



#### CWE Id: [ 388 ](https://cwe.mitre.org/data/definitions/388.html)


#### WASC Id: 20

#### Source ID: 4

### [ Authentication Request Identified ](https://www.zaproxy.org/docs/alerts/10111/)



##### Informational (Low)

### Description

The given request has been identified as an authentication request. The 'Other Info' field contains a set of key=value lines which identify any relevant fields. If the request is in a context which has an Authentication Method set to "Auto-Detect" then this rule will change the authentication to match the request identified.

* URL: http://restaurant:8091/reset-password/new-password
  * Node Name: `http://restaurant:8091/reset-password/new-password ()({username,reset_password_code,new_password})`
  * Method: `POST`
  * Parameter: `username`
  * Attack: ``
  * Evidence: `new_password`
  * Other Info: `userParam=username
userValue=John Doe
passwordParam=new_password`
* URL: http://restaurant:8091/token
  * Node Name: `http://restaurant:8091/token ()(client_id,client_secret,grant_type,password,scope,username)`
  * Method: `POST`
  * Parameter: `username`
  * Attack: ``
  * Evidence: `password`
  * Other Info: `userParam=username
userValue=username
passwordParam=password`


Instances: 2

### Solution

This is an informational alert rather than a vulnerability and so there is nothing to fix.

### Reference


* [ https://www.zaproxy.org/docs/desktop/addons/authentication-helper/auth-req-id/ ](https://www.zaproxy.org/docs/desktop/addons/authentication-helper/auth-req-id/)



#### Source ID: 3

### [ Non-Storable Content ](https://www.zaproxy.org/docs/alerts/10049/)



##### Informational (Medium)

### Description

The response contents are not storable by caching components such as proxy servers. If the response does not contain sensitive, personal or user-specific information, it may benefit from being stored and cached, to improve performance.

* URL: http://restaurant:8091/menu/10
  * Node Name: `http://restaurant:8091/menu/10`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `DELETE `
  * Other Info: ``
* URL: http://restaurant:8091/healthcheck
  * Node Name: `http://restaurant:8091/healthcheck`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `authorization:`
  * Other Info: ``
* URL: http://restaurant:8091/orders
  * Node Name: `http://restaurant:8091/orders ()({delivery_address,phone_number,items:[{menu_item_id,quantity}],coupon_id})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `authorization:`
  * Other Info: ``
* URL: http://restaurant:8091/menu
  * Node Name: `http://restaurant:8091/menu ()({"name":"ZAP","price":1.2,"category":"John Doe","image_url":"John Doe","description":Zaproxy alias impedit expedita quisquam pariatur exercitationem. Nemo rerum eveniet dolores rem quia dignissimos.})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `PUT `
  * Other Info: ``
* URL: http://restaurant:8091/menu/10
  * Node Name: `http://restaurant:8091/menu/10 ()({"name":"ZAP","price":1.2,"category":"John Doe","image_url":"John Doe","description":Zaproxy alias impedit expedita quisquam pariatur exercitationem. Nemo rerum eveniet dolores rem quia dignissimos.})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `PUT `
  * Other Info: ``

Instances: Systemic


### Solution

The content may be marked as storable by ensuring that the following conditions are satisfied:
The request method must be understood by the cache and defined as being cacheable ("GET", "HEAD", and "POST" are currently defined as cacheable)
The response status code must be understood by the cache (one of the 1XX, 2XX, 3XX, 4XX, or 5XX response classes are generally understood)
The "no-store" cache directive must not appear in the request or response header fields
For caching by "shared" caches such as "proxy" caches, the "private" response directive must not appear in the response
For caching by "shared" caches such as "proxy" caches, the "Authorization" header field must not appear in the request, unless the response explicitly allows it (using one of the "must-revalidate", "public", or "s-maxage" Cache-Control response directives)
In addition to the conditions above, at least one of the following conditions must also be satisfied by the response:
It must contain an "Expires" header field
It must contain a "max-age" response directive
For "shared" caches such as "proxy" caches, it must contain a "s-maxage" response directive
It must contain a "Cache Control Extension" that allows it to be cached
It must have a status code that is defined as cacheable by default (200, 203, 204, 206, 300, 301, 404, 405, 410, 414, 501).

### Reference


* [ https://datatracker.ietf.org/doc/html/rfc7234 ](https://datatracker.ietf.org/doc/html/rfc7234)
* [ https://datatracker.ietf.org/doc/html/rfc7231 ](https://datatracker.ietf.org/doc/html/rfc7231)
* [ https://www.w3.org/Protocols/rfc2616/rfc2616-sec13.html ](https://www.w3.org/Protocols/rfc2616/rfc2616-sec13.html)


#### CWE Id: [ 524 ](https://cwe.mitre.org/data/definitions/524.html)


#### WASC Id: 13

#### Source ID: 3


