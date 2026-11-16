# ZAP Scanning Report

ZAP by [Checkmarx](https://checkmarx.com/).


## Summary of Alerts

| Risk Level | Number of Alerts |
| --- | --- |
| High | 2 |
| Medium | 2 |
| Low | 7 |
| Informational | 4 |




## Insights

| Level | Reason | Site | Description | Statistic |
| --- | --- | --- | --- | --- |
| Low | Warning |  | ZAP errors logged - see the zap.log file for details | 6    |
| Low | Warning |  | ZAP warnings logged - see the zap.log file for details | 5    |
| Low | Exceeded High | http://crapi-web | Percentage of slow responses | 61 % |
| Info | Informational | http://crapi-web | Percentage of responses with status code 2xx | 31 % |
| Info | Exceeded Low | http://crapi-web | Percentage of responses with status code 4xx | 42 % |
| Info | Exceeded Low | http://crapi-web | Percentage of responses with status code 5xx | 25 % |
| Info | Informational | http://crapi-web | Percentage of endpoints with content type application/json | 22 % |
| Info | Informational | http://crapi-web | Percentage of endpoints with content type application/problem+json | 36 % |
| Info | Informational | http://crapi-web | Percentage of endpoints with content type image/png | 1 % |
| Info | Informational | http://crapi-web | Percentage of endpoints with content type text/html | 28 % |
| Info | Informational | http://crapi-web | Percentage of endpoints with content type text/plain | 11 % |
| Info | Informational | http://crapi-web | Percentage of endpoints with method DELETE | 2 % |
| Info | Informational | http://crapi-web | Percentage of endpoints with method GET | 70 % |
| Info | Informational | http://crapi-web | Percentage of endpoints with method POST | 25 % |
| Info | Informational | http://crapi-web | Percentage of endpoints with method PUT | 2 % |
| Info | Informational | http://crapi-web | Count of total endpoints | 188    |







## Alerts

| Name | Risk Level | Number of Instances |
| --- | --- | --- |
| Remote File Inclusion | High | 1 |
| SQL Injection | High | 1 |
| Content Security Policy (CSP) Header Not Set | Medium | 3 |
| Cross-Domain Misconfiguration | Medium | Systemic |
| A Server Error response code was returned by the server | Low | 17 |
| Application Error Disclosure | Low | 9 |
| Cross-Origin-Resource-Policy Header Missing or Invalid | Low | Systemic |
| Permissions Policy Header Not Set | Low | 3 |
| Server Leaks Version Information via "Server" HTTP Response Header Field | Low | Systemic |
| Unexpected Content-Type was returned | Low | 57 |
| X-Content-Type-Options Header Missing | Low | 4 |
| A Client Error response code was returned by the server | Informational | 163 |
| Authentication Request Identified | Informational | 4 |
| Non-Storable Content | Informational | Systemic |
| Session Management Response Identified | Informational | 1 |




## Alert Detail



### [ Remote File Inclusion ](https://www.zaproxy.org/docs/alerts/7/)



##### High (Medium)

### Description

Remote File Include (RFI) is an attack technique used to exploit "dynamic file include" mechanisms in web applications. When web applications take user input (URL, parameter value, etc.) and pass them into file include commands, the web application might be tricked into including remote files with malicious code.

Almost all web application frameworks support file inclusion. File inclusion is mainly used for packaging common code into separate files that are later referenced by main application modules. When a web application references an include file, the code in this file may be executed implicitly or explicitly by calling specific procedures. If the choice of module to load is based on elements from the HTTP request, the web application might be vulnerable to RFI.
An attacker can use RFI for:
    * Running malicious code on the server: any code in the included malicious files will be run by the server. If the file include is not executed using some wrapper, code in include files is executed in the context of the server user. This could lead to a complete system compromise.
    * Running malicious code on clients: the attacker's malicious code can manipulate the content of the response sent to the client. The attacker can embed malicious code in the response that will be run by the client (for example, JavaScript to steal the client session cookies).

PHP is particularly vulnerable to RFI attacks due to the extensive use of "file includes" in PHP programming and due to default server configurations that increase susceptibility to an RFI attack.

* URL: http://crapi-web/workshop/api/merchant/contact_mechanic
  * Node Name: `http://crapi-web/workshop/api/merchant/contact_mechanic ()({mechanic_api,mechanic_code,number_of_repeats,repeat_request_if_failed,problem_details,vin})`
  * Method: `POST`
  * Parameter: `mechanic_api`
  * Attack: `http://www.google.com/`
  * Evidence: `<title>Google</title>`
  * Other Info: ``


Instances: 1

### Solution

Phase: Architecture and Design
When the set of acceptable objects, such as filenames or URLs, is limited or known, create a mapping from a set of fixed input values (such as numeric IDs) to the actual filenames or URLs, and reject all other inputs.
For example, ID 1 could map to "inbox.txt" and ID 2 could map to "profile.txt". Features such as the ESAPI AccessReferenceMap provide this capability.

Phases: Architecture and Design; Operation
Run your code in a "jail" or similar sandbox environment that enforces strict boundaries between the process and the operating system. This may effectively restrict which files can be accessed in a particular directory or which commands can be executed by your software.
OS-level examples include the Unix chroot jail, AppArmor, and SELinux. In general, managed code may provide some protection. For example, java.io.FilePermission in the Java SecurityManager allows you to specify restrictions on file operations.
This may not be a feasible solution, and it only limits the impact to the operating system; the rest of your application may still be subject to compromise.
Be careful to avoid CWE-243 and other weaknesses related to jails.
For PHP, the interpreter offers restrictions such as open basedir or safe mode which can make it more difficult for an attacker to escape out of the application. Also consider Suhosin, a hardened PHP extension, which includes various options that disable some of the more dangerous PHP features.

Phase: Implementation
Assume all input is malicious. Use an "accept known good" input validation strategy, i.e., use an allow list of acceptable inputs that strictly conform to specifications. Reject any input that does not strictly conform to specifications, or transform it into something that does. Do not rely exclusively on looking for malicious or malformed inputs (i.e., do not rely on a deny list). However, deny lists can be useful for detecting potential attacks or determining which inputs are so malformed that they should be rejected outright.
When performing input validation, consider all potentially relevant properties, including length, type of input, the full range of acceptable values, missing or extra inputs, syntax, consistency across related fields, and conformance to business rules. As an example of business rule logic, "boat" may be syntactically valid because it only contains alphanumeric characters, but it is not valid if you are expecting colors such as "red" or "blue."
For filenames, use stringent allow lists that limit the character set to be used. If feasible, only allow a single "." character in the filename to avoid weaknesses such as CWE-23, and exclude directory separators such as "/" to avoid CWE-36. Use an allow list of allowable file extensions, which will help to avoid CWE-434.

Phases: Architecture and Design; Operation
Store library, include, and utility files outside of the web document root, if possible. Otherwise, store them in a separate directory and use the web server's access control capabilities to prevent attackers from directly requesting them. One common practice is to define a fixed constant in each calling program, then check for the existence of the constant in the library/include file; if the constant does not exist, then the file was directly requested, and it can exit immediately.
This significantly reduces the chance of an attacker being able to bypass any protection mechanisms that are in the base program but not in the include files. It will also reduce your attack surface.

Phases: Architecture and Design; Implementation
Understand all the potential areas where untrusted inputs can enter your software: parameters or arguments, cookies, anything read from the network, environment variables, reverse DNS lookups, query results, request headers, URL components, e-mail, files, databases, and any external systems that provide data to the application. Remember that such inputs may be obtained indirectly through API calls.
Many file inclusion problems occur because the programmer assumed that certain inputs could not be modified, especially for cookies and URL components.

### Reference


* [ https://owasp.org/www-project-web-security-testing-guide/v42/4-Web_Application_Security_Testing/07-Input_Validation_Testing/11.2-Testing_for_Remote_File_Inclusion ](https://owasp.org/www-project-web-security-testing-guide/v42/4-Web_Application_Security_Testing/07-Input_Validation_Testing/11.2-Testing_for_Remote_File_Inclusion)
* [ https://cwe.mitre.org/data/definitions/98.html ](https://cwe.mitre.org/data/definitions/98.html)


#### CWE Id: [ 98 ](https://cwe.mitre.org/data/definitions/98.html)


#### WASC Id: 5

#### Source ID: 1

### [ SQL Injection ](https://www.zaproxy.org/docs/alerts/40018/)



##### High (Medium)

### Description

SQL injection may be possible.

* URL: http://crapi-web/identity/api/v2/user/pictures
  * Node Name: `http://crapi-web/identity/api/v2/user/pictures ()(multipart:file)`
  * Method: `POST`
  * Parameter: `file`
  * Attack: `application/octet-stream AND 1=1 -- `
  * Evidence: ``
  * Other Info: `The page results were successfully manipulated using the boolean conditions [application/octet-stream AND 1=1 -- ] and [application/octet-stream AND 1=2 -- ]
The parameter value being modified was stripped from the HTML output for the purposes of the comparison.
Data was returned for the original parameter.
The vulnerability was detected by successfully restricting the data originally returned, by manipulating the parameter.`


Instances: 1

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

### [ Content Security Policy (CSP) Header Not Set ](https://www.zaproxy.org/docs/alerts/10038/)



##### Medium (High)

### Description

Content Security Policy (CSP) is an added layer of security that helps to detect and mitigate certain types of attacks, including Cross Site Scripting (XSS) and data injection attacks. These attacks are used for everything from data theft to site defacement or distribution of malware. CSP provides a set of standard HTTP headers that allow website owners to declare approved sources of content that browsers should be allowed to load on that page — covered types are JavaScript, CSS, HTML frames, fonts, images and embeddable objects such as Java applets, ActiveX, audio and video files.

* URL: http://crapi-web/workshop/api/mechanic/receive_report%3Fmechanic_code=TRAC_MECH1&problem_details=My%2520car%2520has%2520engine%2520trouble,%2520and%2520I%2520need%2520urgent%2520help!&vin=0BZCX25UTBJ987271
  * Node Name: `http://crapi-web/workshop/api/mechanic/receive_report (mechanic_code,problem_details,vin)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/apply_coupon
  * Node Name: `http://crapi-web/workshop/api/shop/apply_coupon ()({coupon_code,amount})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders/return_order%3Forder_id=33
  * Node Name: `http://crapi-web/workshop/api/shop/orders/return_order (order_id)`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: ``
  * Other Info: ``


Instances: 3

### Solution

Ensure that your web server, application server, load balancer, etc. is configured to set the Content-Security-Policy header.

### Reference


* [ https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CSP ](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CSP)
* [ https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html ](https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html)
* [ https://www.w3.org/TR/CSP/ ](https://www.w3.org/TR/CSP/)
* [ https://w3c.github.io/webappsec-csp/ ](https://w3c.github.io/webappsec-csp/)
* [ https://web.dev/articles/csp ](https://web.dev/articles/csp)
* [ https://caniuse.com/#feat=contentsecuritypolicy ](https://caniuse.com/#feat=contentsecuritypolicy)
* [ https://content-security-policy.com/ ](https://content-security-policy.com/)


#### CWE Id: [ 693 ](https://cwe.mitre.org/data/definitions/693.html)


#### WASC Id: 15

#### Source ID: 3

### [ Cross-Domain Misconfiguration ](https://www.zaproxy.org/docs/alerts/10098/)



##### Medium (Medium)

### Description

Web browser data loading may be possible, due to a Cross Origin Resource Sharing (CORS) misconfiguration on the web server.

* URL: http://crapi-web/community/api/v2/community/posts/tiSTSUzh4BwtvYSLWPsqu9
  * Node Name: `http://crapi-web/community/api/v2/community/posts/tiSTSUzh4BwtvYSLWPsqu9`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `Access-Control-Allow-Origin: *`
  * Other Info: `The CORS misconfiguration on the web server permits cross-domain read requests from arbitrary third party domains, using unauthenticated APIs on this domain. Web browser implementations do not permit arbitrary third parties to read the response from authenticated APIs, however. This reduces the risk somewhat. This misconfiguration could be used by an attacker to access data that is available in an unauthenticated manner, but which uses some other form of security, such as IP address white-listing.`
* URL: http://crapi-web/community/api/v2/community/posts
  * Node Name: `http://crapi-web/community/api/v2/community/posts ()({content,title})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `Access-Control-Allow-Origin: *`
  * Other Info: `The CORS misconfiguration on the web server permits cross-domain read requests from arbitrary third party domains, using unauthenticated APIs on this domain. Web browser implementations do not permit arbitrary third parties to read the response from authenticated APIs, however. This reduces the risk somewhat. This misconfiguration could be used by an attacker to access data that is available in an unauthenticated manner, but which uses some other form of security, such as IP address white-listing.`
* URL: http://crapi-web/community/api/v2/community/posts/tiSTSUzh4BwtvYSLWPsqu9/comment
  * Node Name: `http://crapi-web/community/api/v2/community/posts/tiSTSUzh4BwtvYSLWPsqu9/comment ()({content})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `Access-Control-Allow-Origin: *`
  * Other Info: `The CORS misconfiguration on the web server permits cross-domain read requests from arbitrary third party domains, using unauthenticated APIs on this domain. Web browser implementations do not permit arbitrary third parties to read the response from authenticated APIs, however. This reduces the risk somewhat. This misconfiguration could be used by an attacker to access data that is available in an unauthenticated manner, but which uses some other form of security, such as IP address white-listing.`
* URL: http://crapi-web/community/api/v2/coupon/new-coupon
  * Node Name: `http://crapi-web/community/api/v2/coupon/new-coupon ()({coupon_code,amount})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `Access-Control-Allow-Origin: *`
  * Other Info: `The CORS misconfiguration on the web server permits cross-domain read requests from arbitrary third party domains, using unauthenticated APIs on this domain. Web browser implementations do not permit arbitrary third parties to read the response from authenticated APIs, however. This reduces the risk somewhat. This misconfiguration could be used by an attacker to access data that is available in an unauthenticated manner, but which uses some other form of security, such as IP address white-listing.`
* URL: http://crapi-web/community/api/v2/coupon/validate-coupon
  * Node Name: `http://crapi-web/community/api/v2/coupon/validate-coupon ()({coupon_code})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `Access-Control-Allow-Origin: *`
  * Other Info: `The CORS misconfiguration on the web server permits cross-domain read requests from arbitrary third party domains, using unauthenticated APIs on this domain. Web browser implementations do not permit arbitrary third parties to read the response from authenticated APIs, however. This reduces the risk somewhat. This misconfiguration could be used by an attacker to access data that is available in an unauthenticated manner, but which uses some other form of security, such as IP address white-listing.`

Instances: Systemic


### Solution

Ensure that sensitive data is not available in an unauthenticated manner (using IP address white-listing, for instance).
Configure the "Access-Control-Allow-Origin" HTTP header to a more restrictive set of domains, or remove all CORS headers entirely, to allow the web browser to enforce the Same Origin Policy (SOP) in a more restrictive manner.

### Reference


* [ https://vulncat.fortify.com/en/detail?category=HTML5&subcategory=Overly%20Permissive%20CORS%20Policy ](https://vulncat.fortify.com/en/detail?category=HTML5&subcategory=Overly%20Permissive%20CORS%20Policy)


#### CWE Id: [ 264 ](https://cwe.mitre.org/data/definitions/264.html)


#### WASC Id: 14

#### Source ID: 3

### [ A Server Error response code was returned by the server ](https://www.zaproxy.org/docs/alerts/100000/)



##### Low (High)

### Description

A response code of 500 was returned by the server.
This may indicate that the application is failing to handle unexpected input correctly.
Raised by the 'Alert on HTTP Response Code Error' script

* URL: http://crapi-web/workshop/api/mechanic/mechanic_report%3F=
  * Node Name: `http://crapi-web/workshop/api/mechanic/mechanic_report`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/mechanic/receive_report%3Fmechanic_code=TRAC_MECH1&problem_details=My%2520car%2520has%2520engine%2520trouble,%2520and%2520I%2520need%2520urgent%2520help!&vin=0BZCX25UTBJ987271
  * Node Name: `http://crapi-web/workshop/api/mechanic/receive_report (mechanic_code,problem_details,vin)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders
  * Node Name: `http://crapi-web/workshop/api/shop/orders`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders/5431844094039838535
  * Node Name: `http://crapi-web/workshop/api/shop/orders/5431844094039838535`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/community/posts/tiSTSUzh4BwtvYSLWPsqu9/comment
  * Node Name: `http://crapi-web/community/api/v2/community/posts/tiSTSUzh4BwtvYSLWPsqu9/comment ()({content})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/coupon/validate-coupon
  * Node Name: `http://crapi-web/community/api/v2/coupon/validate-coupon ()({coupon_code})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v2.7/user/login-with-token
  * Node Name: `http://crapi-web/identity/api/auth/v2.7/user/login-with-token ()({email,token})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v2/check-otp
  * Node Name: `http://crapi-web/identity/api/auth/v2/check-otp ()({otp,password,email})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v3/check-otp
  * Node Name: `http://crapi-web/identity/api/auth/v3/check-otp ()({otp,password,email})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v3/check-otp
  * Node Name: `http://crapi-web/identity/api/auth/v3/check-otp ()({otp,password,email})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `503`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/pictures
  * Node Name: `http://crapi-web/identity/api/v2/user/pictures ()(multipart:file)`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/verify-email-token
  * Node Name: `http://crapi-web/identity/api/v2/user/verify-email-token ()({old_email,new_email,token})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/videos
  * Node Name: `http://crapi-web/identity/api/v2/user/videos ()(multipart:file)`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/merchant/contact_mechanic
  * Node Name: `http://crapi-web/workshop/api/merchant/contact_mechanic ()({mechanic_api,mechanic_code,number_of_repeats,repeat_request_if_failed,problem_details,vin})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/apply_coupon
  * Node Name: `http://crapi-web/workshop/api/shop/apply_coupon ()({coupon_code,amount})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders/return_order%3Forder_id=33
  * Node Name: `http://crapi-web/workshop/api/shop/orders/return_order (order_id)`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/videos/10
  * Node Name: `http://crapi-web/identity/api/v2/user/videos/10 ()({id,videoName,video_url,conversion_params})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``


Instances: 17

### Solution



### Reference



#### CWE Id: [ 388 ](https://cwe.mitre.org/data/definitions/388.html)


#### WASC Id: 20

#### Source ID: 4

### [ Application Error Disclosure ](https://www.zaproxy.org/docs/alerts/90022/)



##### Low (Medium)

### Description

This page contains an error/warning message that may disclose sensitive information like the location of the file that produced the unhandled exception. This information can be used to launch further attacks against the web application. The alert could be a false positive if the error message is found inside a documentation page.

* URL: http://crapi-web/workshop/api/mechanic/receive_report%3Fmechanic_code=TRAC_MECH1&problem_details=My%2520car%2520has%2520engine%2520trouble,%2520and%2520I%2520need%2520urgent%2520help!&vin=0BZCX25UTBJ987271
  * Node Name: `http://crapi-web/workshop/api/mechanic/receive_report (mechanic_code,problem_details,vin)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `HTTP/1.1 500 Internal Server Error`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/community/posts/tiSTSUzh4BwtvYSLWPsqu9/comment
  * Node Name: `http://crapi-web/community/api/v2/community/posts/tiSTSUzh4BwtvYSLWPsqu9/comment ()({content})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `HTTP/1.1 500 Internal Server Error`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v2.7/user/login-with-token
  * Node Name: `http://crapi-web/identity/api/auth/v2.7/user/login-with-token ()({email,token})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `HTTP/1.1 500`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v2/check-otp
  * Node Name: `http://crapi-web/identity/api/auth/v2/check-otp ()({otp,password,email})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `HTTP/1.1 500`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v3/check-otp
  * Node Name: `http://crapi-web/identity/api/auth/v3/check-otp ()({otp,password,email})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `HTTP/1.1 500`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/verify-email-token
  * Node Name: `http://crapi-web/identity/api/v2/user/verify-email-token ()({old_email,new_email,token})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `HTTP/1.1 500`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/merchant/contact_mechanic
  * Node Name: `http://crapi-web/workshop/api/merchant/contact_mechanic ()({mechanic_api,mechanic_code,number_of_repeats,repeat_request_if_failed,problem_details,vin})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `HTTP/1.1 500 Internal Server Error`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/apply_coupon
  * Node Name: `http://crapi-web/workshop/api/shop/apply_coupon ()({coupon_code,amount})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `HTTP/1.1 500 Internal Server Error`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders/return_order%3Forder_id=33
  * Node Name: `http://crapi-web/workshop/api/shop/orders/return_order (order_id)`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `HTTP/1.1 500 Internal Server Error`
  * Other Info: ``


Instances: 9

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

* URL: http://crapi-web/identity/api/v2/user/dashboard
  * Node Name: `http://crapi-web/identity/api/v2/user/dashboard`
  * Method: `GET`
  * Parameter: `Cross-Origin-Resource-Policy`
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/forget-password
  * Node Name: `http://crapi-web/identity/api/auth/forget-password ()({email})`
  * Method: `POST`
  * Parameter: `Cross-Origin-Resource-Policy`
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/pictures
  * Node Name: `http://crapi-web/identity/api/v2/user/pictures ()(multipart:file)`
  * Method: `POST`
  * Parameter: `Cross-Origin-Resource-Policy`
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/reset-password
  * Node Name: `http://crapi-web/identity/api/v2/user/reset-password ()({email,password})`
  * Method: `POST`
  * Parameter: `Cross-Origin-Resource-Policy`
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/videos
  * Node Name: `http://crapi-web/identity/api/v2/user/videos ()(multipart:file)`
  * Method: `POST`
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

### [ Permissions Policy Header Not Set ](https://www.zaproxy.org/docs/alerts/10063/)



##### Low (Medium)

### Description

Permissions Policy Header is an added layer of security that helps to restrict from unauthorized access or usage of browser/client features by web resources. This policy ensures the user privacy by limiting or specifying the features of the browsers can be used by the web resources. Permissions Policy provides a set of standard HTTP headers that allow website owners to limit which features of browsers can be used by the page such as camera, microphone, location, full screen etc.

* URL: http://crapi-web/workshop/api/mechanic/receive_report%3Fmechanic_code=TRAC_MECH1&problem_details=My%2520car%2520has%2520engine%2520trouble,%2520and%2520I%2520need%2520urgent%2520help!&vin=0BZCX25UTBJ987271
  * Node Name: `http://crapi-web/workshop/api/mechanic/receive_report (mechanic_code,problem_details,vin)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/apply_coupon
  * Node Name: `http://crapi-web/workshop/api/shop/apply_coupon ()({coupon_code,amount})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders/return_order%3Forder_id=33
  * Node Name: `http://crapi-web/workshop/api/shop/orders/return_order (order_id)`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: ``
  * Other Info: ``


Instances: 3

### Solution

Ensure that your web server, application server, load balancer, etc. is configured to set the Permissions-Policy header.

### Reference


* [ https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Permissions-Policy ](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Permissions-Policy)
* [ https://developer.chrome.com/blog/feature-policy/ ](https://developer.chrome.com/blog/feature-policy/)
* [ https://scotthelme.co.uk/a-new-security-header-feature-policy/ ](https://scotthelme.co.uk/a-new-security-header-feature-policy/)
* [ https://w3c.github.io/webappsec-feature-policy/ ](https://w3c.github.io/webappsec-feature-policy/)
* [ https://www.smashingmagazine.com/2018/12/feature-policy/ ](https://www.smashingmagazine.com/2018/12/feature-policy/)


#### CWE Id: [ 693 ](https://cwe.mitre.org/data/definitions/693.html)


#### WASC Id: 15

#### Source ID: 3

### [ Server Leaks Version Information via "Server" HTTP Response Header Field ](https://www.zaproxy.org/docs/alerts/10036/)



##### Low (High)

### Description

The web/application server is leaking version information via the "Server" HTTP response header. Access to such information may facilitate attackers identifying other vulnerabilities your web/application server is subject to.

* URL: http://crapi-web/identity/api/auth/forget-password
  * Node Name: `http://crapi-web/identity/api/auth/forget-password ()({email})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `openresty/1.27.1.2`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/login
  * Node Name: `http://crapi-web/identity/api/auth/login ()({email,password})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `openresty/1.27.1.2`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/signup
  * Node Name: `http://crapi-web/identity/api/auth/signup ()({email,name,number,password})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `openresty/1.27.1.2`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v2/check-otp
  * Node Name: `http://crapi-web/identity/api/auth/v2/check-otp ()({otp,password,email})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `openresty/1.27.1.2`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v3/check-otp
  * Node Name: `http://crapi-web/identity/api/auth/v3/check-otp ()({otp,password,email})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `openresty/1.27.1.2`
  * Other Info: ``

Instances: Systemic


### Solution

Ensure that your web server, application server, load balancer, etc. is configured to suppress the "Server" header or provide generic details.

### Reference


* [ https://httpd.apache.org/docs/current/mod/core.html#servertokens ](https://httpd.apache.org/docs/current/mod/core.html#servertokens)
* [ https://learn.microsoft.com/en-us/previous-versions/msp-n-p/ff648552(v=pandp.10) ](https://learn.microsoft.com/en-us/previous-versions/msp-n-p/ff648552(v=pandp.10))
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

* URL: http://crapi-web
  * Node Name: `http://crapi-web`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/
  * Node Name: `http://crapi-web/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/284454422054335412
  * Node Name: `http://crapi-web/284454422054335412`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/community
  * Node Name: `http://crapi-web/community`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/computeMetadata/v1/
  * Node Name: `http://crapi-web/computeMetadata/v1/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/identity
  * Node Name: `http://crapi-web/identity`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/latest/meta-data/
  * Node Name: `http://crapi-web/latest/meta-data/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/metadata/instance
  * Node Name: `http://crapi-web/metadata/instance`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/metadata/v1
  * Node Name: `http://crapi-web/metadata/v1`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/opc/v1/instance/
  * Node Name: `http://crapi-web/opc/v1/instance/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/opc/v2/instance/
  * Node Name: `http://crapi-web/opc/v2/instance/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/openstack/latest/meta_data.json
  * Node Name: `http://crapi-web/openstack/latest/meta_data.json`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop
  * Node Name: `http://crapi-web/workshop`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/
  * Node Name: `http://crapi-web/workshop/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/6455378733787689333
  * Node Name: `http://crapi-web/workshop/6455378733787689333`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api
  * Node Name: `http://crapi-web/workshop/api`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/
  * Node Name: `http://crapi-web/workshop/api/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/2547214647916944950
  * Node Name: `http://crapi-web/workshop/api/2547214647916944950`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/management
  * Node Name: `http://crapi-web/workshop/api/management`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/management/
  * Node Name: `http://crapi-web/workshop/api/management/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/management/3084138192438731196
  * Node Name: `http://crapi-web/workshop/api/management/3084138192438731196`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/management/users
  * Node Name: `http://crapi-web/workshop/api/management/users`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/management/users/
  * Node Name: `http://crapi-web/workshop/api/management/users/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/management/users/6136112333912397020
  * Node Name: `http://crapi-web/workshop/api/management/users/6136112333912397020`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/management/users/all/
  * Node Name: `http://crapi-web/workshop/api/management/users/all/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/mechanic
  * Node Name: `http://crapi-web/workshop/api/mechanic`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/mechanic/8236538156934992113
  * Node Name: `http://crapi-web/workshop/api/mechanic/8236538156934992113`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/mechanic/actuator/health
  * Node Name: `http://crapi-web/workshop/api/mechanic/actuator/health`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/mechanic/mechanic_report%3F=
  * Node Name: `http://crapi-web/workshop/api/mechanic/mechanic_report`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/mechanic/mechanic_report/
  * Node Name: `http://crapi-web/workshop/api/mechanic/mechanic_report/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/mechanic/receive_report%3Fmechanic_code=TRAC_MECH1&problem_details=My%2520car%2520has%2520engine%2520trouble,%2520and%2520I%2520need%2520urgent%2520help!&vin=0BZCX25UTBJ987271
  * Node Name: `http://crapi-web/workshop/api/mechanic/receive_report (mechanic_code,problem_details,vin)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/mechanic/receive_report/
  * Node Name: `http://crapi-web/workshop/api/mechanic/receive_report/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/mechanic/service_requests/
  * Node Name: `http://crapi-web/workshop/api/mechanic/service_requests/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/merchant
  * Node Name: `http://crapi-web/workshop/api/merchant`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/merchant/
  * Node Name: `http://crapi-web/workshop/api/merchant/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/merchant/3652283138325060371
  * Node Name: `http://crapi-web/workshop/api/merchant/3652283138325060371`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop
  * Node Name: `http://crapi-web/workshop/api/shop`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/
  * Node Name: `http://crapi-web/workshop/api/shop/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/4748940448256671165
  * Node Name: `http://crapi-web/workshop/api/shop/4748940448256671165`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders
  * Node Name: `http://crapi-web/workshop/api/shop/orders`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders/
  * Node Name: `http://crapi-web/workshop/api/shop/orders/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders/1/
  * Node Name: `http://crapi-web/workshop/api/shop/orders/1/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders/5431844094039838535
  * Node Name: `http://crapi-web/workshop/api/shop/orders/5431844094039838535`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders/all/
  * Node Name: `http://crapi-web/workshop/api/shop/orders/all/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/products/
  * Node Name: `http://crapi-web/workshop/api/shop/products/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/return_qr_code
  * Node Name: `http://crapi-web/workshop/api/shop/return_qr_code`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `image/png`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/return_qr_code/
  * Node Name: `http://crapi-web/workshop/api/shop/return_qr_code/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/mechanic/signup/
  * Node Name: `http://crapi-web/workshop/api/mechanic/signup/ ()({name,email,number,password,mechanic_code})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/merchant/contact_mechanic
  * Node Name: `http://crapi-web/workshop/api/merchant/contact_mechanic ()({mechanic_api,mechanic_code,number_of_repeats,repeat_request_if_failed,problem_details,vin})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/merchant/contact_mechanic/
  * Node Name: `http://crapi-web/workshop/api/merchant/contact_mechanic/ ()({mechanic_api,mechanic_code,number_of_repeats,repeat_request_if_failed,problem_details,vin})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/apply_coupon
  * Node Name: `http://crapi-web/workshop/api/shop/apply_coupon ()({coupon_code,amount})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/apply_coupon/
  * Node Name: `http://crapi-web/workshop/api/shop/apply_coupon/ ()({coupon_code,amount})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders/
  * Node Name: `http://crapi-web/workshop/api/shop/orders/ ()({product_id,quantity})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders/return_order%3Forder_id=33
  * Node Name: `http://crapi-web/workshop/api/shop/orders/return_order (order_id)`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders/return_order/
  * Node Name: `http://crapi-web/workshop/api/shop/orders/return_order/`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/products/
  * Node Name: `http://crapi-web/workshop/api/shop/products/ ()({name,image_url,price})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders/1/
  * Node Name: `http://crapi-web/workshop/api/shop/orders/1/ ()({product_id,quantity})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``


Instances: 57

### Solution



### Reference




#### Source ID: 4

### [ X-Content-Type-Options Header Missing ](https://www.zaproxy.org/docs/alerts/10021/)



##### Low (Medium)

### Description

The Anti-MIME-Sniffing header X-Content-Type-Options was not set to 'nosniff'. This allows older versions of Internet Explorer and Chrome to perform MIME-sniffing on the response body, potentially causing the response body to be interpreted and displayed as a content type other than the declared content type. Current (early 2014) and legacy versions of Firefox will use the declared content type (if one is set), rather than performing MIME-sniffing.

* URL: http://crapi-web/community/api/v2/community/posts/recent%3Flimit=30&offset=0
  * Node Name: `http://crapi-web/community/api/v2/community/posts/recent (limit,offset)`
  * Method: `GET`
  * Parameter: `x-content-type-options`
  * Attack: ``
  * Evidence: ``
  * Other Info: `This issue still applies to error type pages (401, 403, 500, etc.) as those pages are often still affected by injection issues, in which case there is still concern for browsers sniffing pages away from their actual content type.
At "High" threshold this scan rule will not alert on client or server error responses.`
* URL: http://crapi-web/community/api/v2/community/posts
  * Node Name: `http://crapi-web/community/api/v2/community/posts ()({content,title})`
  * Method: `POST`
  * Parameter: `x-content-type-options`
  * Attack: ``
  * Evidence: ``
  * Other Info: `This issue still applies to error type pages (401, 403, 500, etc.) as those pages are often still affected by injection issues, in which case there is still concern for browsers sniffing pages away from their actual content type.
At "High" threshold this scan rule will not alert on client or server error responses.`
* URL: http://crapi-web/community/api/v2/coupon/new-coupon
  * Node Name: `http://crapi-web/community/api/v2/coupon/new-coupon ()({coupon_code,amount})`
  * Method: `POST`
  * Parameter: `x-content-type-options`
  * Attack: ``
  * Evidence: ``
  * Other Info: `This issue still applies to error type pages (401, 403, 500, etc.) as those pages are often still affected by injection issues, in which case there is still concern for browsers sniffing pages away from their actual content type.
At "High" threshold this scan rule will not alert on client or server error responses.`
* URL: http://crapi-web/community/api/v2/coupon/validate-coupon
  * Node Name: `http://crapi-web/community/api/v2/coupon/validate-coupon ()({coupon_code})`
  * Method: `POST`
  * Parameter: `x-content-type-options`
  * Attack: ``
  * Evidence: ``
  * Other Info: `This issue still applies to error type pages (401, 403, 500, etc.) as those pages are often still affected by injection issues, in which case there is still concern for browsers sniffing pages away from their actual content type.
At "High" threshold this scan rule will not alert on client or server error responses.`


Instances: 4

### Solution

Ensure that the application/web server sets the Content-Type header appropriately, and that it sets the X-Content-Type-Options header to 'nosniff' for all web pages.
If possible, ensure that the end user uses a standards-compliant and modern web browser that does not perform MIME-sniffing at all, or that can be directed by the web application/web server to not perform MIME-sniffing.

### Reference


* [ https://learn.microsoft.com/en-us/previous-versions/windows/internet-explorer/ie-developer/compatibility/gg622941(v=vs.85) ](https://learn.microsoft.com/en-us/previous-versions/windows/internet-explorer/ie-developer/compatibility/gg622941(v=vs.85))
* [ https://owasp.org/www-community/Security_Headers ](https://owasp.org/www-community/Security_Headers)


#### CWE Id: [ 693 ](https://cwe.mitre.org/data/definitions/693.html)


#### WASC Id: 15

#### Source ID: 3

### [ A Client Error response code was returned by the server ](https://www.zaproxy.org/docs/alerts/100000/)



##### Informational (High)

### Description

A response code of 400 was returned by the server.
This may indicate that the application is failing to handle unexpected input correctly.
Raised by the 'Alert on HTTP Response Code Error' script

* URL: http://crapi-web/identity/api/v2/admin/videos/12345
  * Node Name: `http://crapi-web/identity/api/v2/admin/videos/12345`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/admin/videos/12345/
  * Node Name: `http://crapi-web/identity/api/v2/admin/videos/12345/`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/videos/1
  * Node Name: `http://crapi-web/identity/api/v2/user/videos/1`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/videos/1/
  * Node Name: `http://crapi-web/identity/api/v2/user/videos/1/`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/284454422054335412
  * Node Name: `http://crapi-web/284454422054335412`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/
  * Node Name: `http://crapi-web/community/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/4452355138562260109
  * Node Name: `http://crapi-web/community/4452355138562260109`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/api
  * Node Name: `http://crapi-web/community/api`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/api/
  * Node Name: `http://crapi-web/community/api/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/api/1435822463297273913
  * Node Name: `http://crapi-web/community/api/1435822463297273913`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2
  * Node Name: `http://crapi-web/community/api/v2`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/
  * Node Name: `http://crapi-web/community/api/v2/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/8504229708599159294
  * Node Name: `http://crapi-web/community/api/v2/8504229708599159294`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/community
  * Node Name: `http://crapi-web/community/api/v2/community`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/community/
  * Node Name: `http://crapi-web/community/api/v2/community/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/community/6472136096367757811
  * Node Name: `http://crapi-web/community/api/v2/community/6472136096367757811`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/community/posts
  * Node Name: `http://crapi-web/community/api/v2/community/posts`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `405`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/community/posts/
  * Node Name: `http://crapi-web/community/api/v2/community/posts/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/community/posts/5826465721302590593
  * Node Name: `http://crapi-web/community/api/v2/community/posts/5826465721302590593`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/community/posts/recent/
  * Node Name: `http://crapi-web/community/api/v2/community/posts/recent/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/community/posts/tiSTSUzh4BwtvYSLWPsqu9
  * Node Name: `http://crapi-web/community/api/v2/community/posts/tiSTSUzh4BwtvYSLWPsqu9`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/community/posts/tiSTSUzh4BwtvYSLWPsqu9/
  * Node Name: `http://crapi-web/community/api/v2/community/posts/tiSTSUzh4BwtvYSLWPsqu9/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/community/posts/tiSTSUzh4BwtvYSLWPsqu9/1162103395617858492
  * Node Name: `http://crapi-web/community/api/v2/community/posts/tiSTSUzh4BwtvYSLWPsqu9/1162103395617858492`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/coupon
  * Node Name: `http://crapi-web/community/api/v2/coupon`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/coupon/
  * Node Name: `http://crapi-web/community/api/v2/coupon/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/coupon/1194983430314508284
  * Node Name: `http://crapi-web/community/api/v2/coupon/1194983430314508284`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/computeMetadata/v1/
  * Node Name: `http://crapi-web/computeMetadata/v1/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/
  * Node Name: `http://crapi-web/identity/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/1199838610807127558
  * Node Name: `http://crapi-web/identity/1199838610807127558`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api
  * Node Name: `http://crapi-web/identity/api`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/
  * Node Name: `http://crapi-web/identity/api/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/3502955171840905175
  * Node Name: `http://crapi-web/identity/api/3502955171840905175`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth
  * Node Name: `http://crapi-web/identity/api/auth`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/
  * Node Name: `http://crapi-web/identity/api/auth/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/4396813678380818060
  * Node Name: `http://crapi-web/identity/api/auth/4396813678380818060`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v2
  * Node Name: `http://crapi-web/identity/api/auth/v2`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v2.7
  * Node Name: `http://crapi-web/identity/api/auth/v2.7`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v2.7/
  * Node Name: `http://crapi-web/identity/api/auth/v2.7/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v2.7/3968037951566490859
  * Node Name: `http://crapi-web/identity/api/auth/v2.7/3968037951566490859`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v2.7/user
  * Node Name: `http://crapi-web/identity/api/auth/v2.7/user`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v2.7/user/
  * Node Name: `http://crapi-web/identity/api/auth/v2.7/user/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v2.7/user/7047156208880244817
  * Node Name: `http://crapi-web/identity/api/auth/v2.7/user/7047156208880244817`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v2/
  * Node Name: `http://crapi-web/identity/api/auth/v2/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v2/5896895761684842161
  * Node Name: `http://crapi-web/identity/api/auth/v2/5896895761684842161`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v3
  * Node Name: `http://crapi-web/identity/api/auth/v3`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v3/
  * Node Name: `http://crapi-web/identity/api/auth/v3/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v3/3884011667948008570
  * Node Name: `http://crapi-web/identity/api/auth/v3/3884011667948008570`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v4.0
  * Node Name: `http://crapi-web/identity/api/auth/v4.0`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v4.0/
  * Node Name: `http://crapi-web/identity/api/auth/v4.0/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v4.0/5674809251573174582
  * Node Name: `http://crapi-web/identity/api/auth/v4.0/5674809251573174582`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v4.0/user
  * Node Name: `http://crapi-web/identity/api/auth/v4.0/user`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v4.0/user/
  * Node Name: `http://crapi-web/identity/api/auth/v4.0/user/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v4.0/user/9038828191488771868
  * Node Name: `http://crapi-web/identity/api/auth/v4.0/user/9038828191488771868`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2
  * Node Name: `http://crapi-web/identity/api/v2`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/
  * Node Name: `http://crapi-web/identity/api/v2/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/2641346127272970295
  * Node Name: `http://crapi-web/identity/api/v2/2641346127272970295`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/admin
  * Node Name: `http://crapi-web/identity/api/v2/admin`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/admin/
  * Node Name: `http://crapi-web/identity/api/v2/admin/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/admin/7101003307767280954
  * Node Name: `http://crapi-web/identity/api/v2/admin/7101003307767280954`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/admin/videos
  * Node Name: `http://crapi-web/identity/api/v2/admin/videos`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/admin/videos/
  * Node Name: `http://crapi-web/identity/api/v2/admin/videos/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/admin/videos/3726892129219479643
  * Node Name: `http://crapi-web/identity/api/v2/admin/videos/3726892129219479643`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `405`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user
  * Node Name: `http://crapi-web/identity/api/v2/user`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/
  * Node Name: `http://crapi-web/identity/api/v2/user/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/3128205698461580844
  * Node Name: `http://crapi-web/identity/api/v2/user/3128205698461580844`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/dashboard/
  * Node Name: `http://crapi-web/identity/api/v2/user/dashboard/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/videos
  * Node Name: `http://crapi-web/identity/api/v2/user/videos`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `405`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/videos/
  * Node Name: `http://crapi-web/identity/api/v2/user/videos/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/videos/1
  * Node Name: `http://crapi-web/identity/api/v2/user/videos/1`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/videos/1/
  * Node Name: `http://crapi-web/identity/api/v2/user/videos/1/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/videos/2621279593096529176
  * Node Name: `http://crapi-web/identity/api/v2/user/videos/2621279593096529176`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/videos/convert_video%3Fvideo_id=http%253A%252F%252Fwww.google.com%252F
  * Node Name: `http://crapi-web/identity/api/v2/user/videos/convert_video (video_id)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/videos/convert_video%3Fvideo_id=1
  * Node Name: `http://crapi-web/identity/api/v2/user/videos/convert_video (video_id)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `403`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/videos/convert_video/
  * Node Name: `http://crapi-web/identity/api/v2/user/videos/convert_video/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/vehicle
  * Node Name: `http://crapi-web/identity/api/v2/vehicle`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/vehicle/
  * Node Name: `http://crapi-web/identity/api/v2/vehicle/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/vehicle/1929186d-8b67-4163-a208-de52a41f7301
  * Node Name: `http://crapi-web/identity/api/v2/vehicle/1929186d-8b67-4163-a208-de52a41f7301`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/vehicle/1929186d-8b67-4163-a208-de52a41f7301/
  * Node Name: `http://crapi-web/identity/api/v2/vehicle/1929186d-8b67-4163-a208-de52a41f7301/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/vehicle/1929186d-8b67-4163-a208-de52a41f7301/7059989547395556948
  * Node Name: `http://crapi-web/identity/api/v2/vehicle/1929186d-8b67-4163-a208-de52a41f7301/7059989547395556948`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/vehicle/1929186d-8b67-4163-a208-de52a41f7301/location/
  * Node Name: `http://crapi-web/identity/api/v2/vehicle/1929186d-8b67-4163-a208-de52a41f7301/location/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/vehicle/783402808087606900
  * Node Name: `http://crapi-web/identity/api/v2/vehicle/783402808087606900`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/vehicle/vehicles/
  * Node Name: `http://crapi-web/identity/api/v2/vehicle/vehicles/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/latest/meta-data/
  * Node Name: `http://crapi-web/latest/meta-data/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/metadata/instance
  * Node Name: `http://crapi-web/metadata/instance`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/metadata/v1
  * Node Name: `http://crapi-web/metadata/v1`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/opc/v1/instance/
  * Node Name: `http://crapi-web/opc/v1/instance/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/opc/v2/instance/
  * Node Name: `http://crapi-web/opc/v2/instance/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/openstack/latest/meta_data.json
  * Node Name: `http://crapi-web/openstack/latest/meta_data.json`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/
  * Node Name: `http://crapi-web/workshop/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/6455378733787689333
  * Node Name: `http://crapi-web/workshop/6455378733787689333`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api
  * Node Name: `http://crapi-web/workshop/api`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/
  * Node Name: `http://crapi-web/workshop/api/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/2547214647916944950
  * Node Name: `http://crapi-web/workshop/api/2547214647916944950`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/management
  * Node Name: `http://crapi-web/workshop/api/management`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/management/
  * Node Name: `http://crapi-web/workshop/api/management/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/management/3084138192438731196
  * Node Name: `http://crapi-web/workshop/api/management/3084138192438731196`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/management/users
  * Node Name: `http://crapi-web/workshop/api/management/users`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/management/users/
  * Node Name: `http://crapi-web/workshop/api/management/users/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/management/users/6136112333912397020
  * Node Name: `http://crapi-web/workshop/api/management/users/6136112333912397020`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/management/users/all/
  * Node Name: `http://crapi-web/workshop/api/management/users/all/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/mechanic/8236538156934992113
  * Node Name: `http://crapi-web/workshop/api/mechanic/8236538156934992113`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/mechanic/actuator/health
  * Node Name: `http://crapi-web/workshop/api/mechanic/actuator/health`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/mechanic/mechanic_report%3Freport_id=http%253A%252F%252Fwww.google.com%252F
  * Node Name: `http://crapi-web/workshop/api/mechanic/mechanic_report (report_id)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/mechanic/mechanic_report/
  * Node Name: `http://crapi-web/workshop/api/mechanic/mechanic_report/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/mechanic/receive_report/
  * Node Name: `http://crapi-web/workshop/api/mechanic/receive_report/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/mechanic/service_requests/
  * Node Name: `http://crapi-web/workshop/api/mechanic/service_requests/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/merchant
  * Node Name: `http://crapi-web/workshop/api/merchant`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/merchant/
  * Node Name: `http://crapi-web/workshop/api/merchant/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/merchant/3652283138325060371
  * Node Name: `http://crapi-web/workshop/api/merchant/3652283138325060371`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop
  * Node Name: `http://crapi-web/workshop/api/shop`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/
  * Node Name: `http://crapi-web/workshop/api/shop/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/4748940448256671165
  * Node Name: `http://crapi-web/workshop/api/shop/4748940448256671165`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders/
  * Node Name: `http://crapi-web/workshop/api/shop/orders/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders/1/
  * Node Name: `http://crapi-web/workshop/api/shop/orders/1/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders/all/
  * Node Name: `http://crapi-web/workshop/api/shop/orders/all/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/products/
  * Node Name: `http://crapi-web/workshop/api/shop/products/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/return_qr_code/
  * Node Name: `http://crapi-web/workshop/api/shop/return_qr_code/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/community/posts/
  * Node Name: `http://crapi-web/community/api/v2/community/posts/ ()({content,title})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/community/posts/tiSTSUzh4BwtvYSLWPsqu9/comment/
  * Node Name: `http://crapi-web/community/api/v2/community/posts/tiSTSUzh4BwtvYSLWPsqu9/comment/ ()({content})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/coupon/new-coupon/
  * Node Name: `http://crapi-web/community/api/v2/coupon/new-coupon/ ()({coupon_code,amount})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/community/api/v2/coupon/validate-coupon/
  * Node Name: `http://crapi-web/community/api/v2/coupon/validate-coupon/ ()({coupon_code})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/forget-password
  * Node Name: `http://crapi-web/identity/api/auth/forget-password ()({email})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/forget-password
  * Node Name: `http://crapi-web/identity/api/auth/forget-password ()({email})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/forget-password/
  * Node Name: `http://crapi-web/identity/api/auth/forget-password/ ()({email})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/login
  * Node Name: `http://crapi-web/identity/api/auth/login ()({email,password})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/login
  * Node Name: `http://crapi-web/identity/api/auth/login ()({email,password})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `401`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/login/
  * Node Name: `http://crapi-web/identity/api/auth/login/ ()({email,password})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/signup
  * Node Name: `http://crapi-web/identity/api/auth/signup ()({email,name,number,password})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/signup
  * Node Name: `http://crapi-web/identity/api/auth/signup ()({email,name,number,password})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `403`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/signup/
  * Node Name: `http://crapi-web/identity/api/auth/signup/ ()({email,name,number,password})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v2.7/user/login-with-token
  * Node Name: `http://crapi-web/identity/api/auth/v2.7/user/login-with-token ()({email,token})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v2.7/user/login-with-token/
  * Node Name: `http://crapi-web/identity/api/auth/v2.7/user/login-with-token/ ()({email,token})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v2/check-otp/
  * Node Name: `http://crapi-web/identity/api/auth/v2/check-otp/ ()({otp,password,email})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v3/check-otp/
  * Node Name: `http://crapi-web/identity/api/auth/v3/check-otp/ ()({otp,password,email})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v4.0/user/login-with-token
  * Node Name: `http://crapi-web/identity/api/auth/v4.0/user/login-with-token ()({email,token})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `403`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v4.0/user/login-with-token/
  * Node Name: `http://crapi-web/identity/api/auth/v4.0/user/login-with-token/ ()({email,token})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/change-email
  * Node Name: `http://crapi-web/identity/api/v2/user/change-email ()({new_email,old_email})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/change-email
  * Node Name: `http://crapi-web/identity/api/v2/user/change-email ()({new_email,old_email})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/change-email/
  * Node Name: `http://crapi-web/identity/api/v2/user/change-email/ ()({new_email,old_email})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/pictures/
  * Node Name: `http://crapi-web/identity/api/v2/user/pictures/ ()(multipart:file)`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/reset-password/
  * Node Name: `http://crapi-web/identity/api/v2/user/reset-password/ ()({email,password})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/verify-email-token/
  * Node Name: `http://crapi-web/identity/api/v2/user/verify-email-token/ ()({old_email,new_email,token})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/videos/
  * Node Name: `http://crapi-web/identity/api/v2/user/videos/ ()(multipart:file)`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/vehicle/add_vehicle
  * Node Name: `http://crapi-web/identity/api/v2/vehicle/add_vehicle ()({pincode,vin})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/vehicle/add_vehicle
  * Node Name: `http://crapi-web/identity/api/v2/vehicle/add_vehicle ()({pincode,vin})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `403`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/vehicle/add_vehicle/
  * Node Name: `http://crapi-web/identity/api/v2/vehicle/add_vehicle/ ()({pincode,vin})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/vehicle/resend_email/
  * Node Name: `http://crapi-web/identity/api/v2/vehicle/resend_email/`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/mechanic/signup
  * Node Name: `http://crapi-web/workshop/api/mechanic/signup ()({name,email,number,password,mechanic_code})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/mechanic/signup/
  * Node Name: `http://crapi-web/workshop/api/mechanic/signup/ ()({name,email,number,password,mechanic_code})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/merchant/contact_mechanic
  * Node Name: `http://crapi-web/workshop/api/merchant/contact_mechanic ()({mechanic_api,mechanic_code,number_of_repeats,repeat_request_if_failed,problem_details,vin})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/merchant/contact_mechanic
  * Node Name: `http://crapi-web/workshop/api/merchant/contact_mechanic ()({mechanic_api,mechanic_code,number_of_repeats,repeat_request_if_failed,problem_details,vin})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/merchant/contact_mechanic/
  * Node Name: `http://crapi-web/workshop/api/merchant/contact_mechanic/ ()({mechanic_api,mechanic_code,number_of_repeats,repeat_request_if_failed,problem_details,vin})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/apply_coupon
  * Node Name: `http://crapi-web/workshop/api/shop/apply_coupon ()({coupon_code,amount})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/apply_coupon/
  * Node Name: `http://crapi-web/workshop/api/shop/apply_coupon/ ()({coupon_code,amount})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders
  * Node Name: `http://crapi-web/workshop/api/shop/orders ()({product_id,quantity})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders/
  * Node Name: `http://crapi-web/workshop/api/shop/orders/ ()({product_id,quantity})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders/return_order/
  * Node Name: `http://crapi-web/workshop/api/shop/orders/return_order/`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/products
  * Node Name: `http://crapi-web/workshop/api/shop/products ()({name,image_url,price})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/products/
  * Node Name: `http://crapi-web/workshop/api/shop/products/ ()({name,image_url,price})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/videos/10
  * Node Name: `http://crapi-web/identity/api/v2/user/videos/10 ()({id,videoName,video_url,conversion_params})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `400`
  * Other Info: ``
* URL: http://crapi-web/identity/api/v2/user/videos/10/
  * Node Name: `http://crapi-web/identity/api/v2/user/videos/10/ ()({id,videoName,video_url,conversion_params})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders/1
  * Node Name: `http://crapi-web/workshop/api/shop/orders/1 ()({product_id,quantity})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `403`
  * Other Info: ``
* URL: http://crapi-web/workshop/api/shop/orders/1/
  * Node Name: `http://crapi-web/workshop/api/shop/orders/1/ ()({product_id,quantity})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``


Instances: 163

### Solution



### Reference



#### CWE Id: [ 388 ](https://cwe.mitre.org/data/definitions/388.html)


#### WASC Id: 20

#### Source ID: 4

### [ Authentication Request Identified ](https://www.zaproxy.org/docs/alerts/10111/)



##### Informational (Low)

### Description

The given request has been identified as an authentication request. The 'Other Info' field contains a set of key=value lines which identify any relevant fields. If the request is in a context which has an Authentication Method set to "Auto-Detect" then this rule will change the authentication to match the request identified.

* URL: http://crapi-web/identity/api/auth/v2/check-otp
  * Node Name: `http://crapi-web/identity/api/auth/v2/check-otp ()({otp,password,email})`
  * Method: `POST`
  * Parameter: `email`
  * Attack: ``
  * Evidence: `password`
  * Other Info: `userParam=email
userValue=zaproxy@example.com
passwordParam=password`
* URL: http://crapi-web/identity/api/auth/v3/check-otp
  * Node Name: `http://crapi-web/identity/api/auth/v3/check-otp ()({otp,password,email})`
  * Method: `POST`
  * Parameter: `email`
  * Attack: ``
  * Evidence: `password`
  * Other Info: `userParam=email
userValue=zaproxy@example.com
passwordParam=password`
* URL: http://crapi-web/identity/api/v2/user/reset-password
  * Node Name: `http://crapi-web/identity/api/v2/user/reset-password ()({email,password})`
  * Method: `POST`
  * Parameter: `email`
  * Attack: ``
  * Evidence: `password`
  * Other Info: `userParam=email
userValue=zaproxy@example.com
passwordParam=password`
* URL: http://crapi-web/identity/api/auth/login
  * Node Name: `http://crapi-web/identity/api/auth/login ()({email,password})`
  * Method: `POST`
  * Parameter: `email`
  * Attack: ``
  * Evidence: `password`
  * Other Info: `userParam=email
userValue=zaproxy@example.com
passwordParam=password`


Instances: 4

### Solution

This is an informational alert rather than a vulnerability and so there is nothing to fix.

### Reference


* [ https://www.zaproxy.org/docs/desktop/addons/authentication-helper/auth-req-id/ ](https://www.zaproxy.org/docs/desktop/addons/authentication-helper/auth-req-id/)



#### Source ID: 3

### [ Non-Storable Content ](https://www.zaproxy.org/docs/alerts/10049/)



##### Informational (Medium)

### Description

The response contents are not storable by caching components such as proxy servers. If the response does not contain sensitive, personal or user-specific information, it may benefit from being stored and cached, to improve performance.

* URL: http://crapi-web/identity/api/auth/forget-password
  * Node Name: `http://crapi-web/identity/api/auth/forget-password ()({email})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `no-store`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/login
  * Node Name: `http://crapi-web/identity/api/auth/login ()({email,password})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `no-store`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/signup
  * Node Name: `http://crapi-web/identity/api/auth/signup ()({email,name,number,password})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `no-store`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v2/check-otp
  * Node Name: `http://crapi-web/identity/api/auth/v2/check-otp ()({otp,password,email})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `no-store`
  * Other Info: ``
* URL: http://crapi-web/identity/api/auth/v3/check-otp
  * Node Name: `http://crapi-web/identity/api/auth/v3/check-otp ()({otp,password,email})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `no-store`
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

### [ Session Management Response Identified ](https://www.zaproxy.org/docs/alerts/10112/)



##### Informational (Medium)

### Description

The given response has been identified as containing a session management token. The 'Other Info' field contains a set of header tokens that can be used in the Header Based Session Management Method. If the request is in a context which has a Session Management Method set to "Auto-Detect" then this rule will change the session management to use the tokens identified.

* URL: http://crapi-web/community/api/v2/coupon/new-coupon
  * Node Name: `http://crapi-web/community/api/v2/coupon/new-coupon ()({coupon_code,amount})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: ``
  * Other Info: `json:`


Instances: 1

### Solution

This is an informational alert rather than a vulnerability and so there is nothing to fix.

### Reference


* [ https://www.zaproxy.org/docs/desktop/addons/authentication-helper/session-mgmt-id/ ](https://www.zaproxy.org/docs/desktop/addons/authentication-helper/session-mgmt-id/)



#### Source ID: 3


