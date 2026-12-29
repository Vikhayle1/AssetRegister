# AssetRegister – Video Demonstration

## Demonstration Video

[Watch the AssetRegister demonstration on YouTube](https://youtu.be/V0bHgHWPV-g)

This demonstration showcases the functionality of the IT Asset Register application, including asset capturing, approval workflows, dynamic asset types, email notifications and automated reminders.

## Video Walkthrough

| Timestamp | Demonstration |
| --- | --- |
| [0:00](https://youtu.be/V0bHgHWPV-g?t=0) – 1:35 | Sign in as the capturer and capture a laptop, including its specifications, vendor and purchase information. Submit the asset for approval. |
| [1:35](https://youtu.be/V0bHgHWPV-g?t=95) – 2:47 | Capture a UPS, demonstrating how the form dynamically changes according to the selected asset type. |
| [2:47](https://youtu.be/V0bHgHWPV-g?t=167) – 3:10 | Sign in as the approver, view pending submissions and approve the laptop. |
| [3:10](https://youtu.be/V0bHgHWPV-g?t=190) – 3:28 | Reject the UPS with the reason "Defective" and display the approval history. |
| [3:28](https://youtu.be/V0bHgHWPV-g?t=208) – 4:00 | Create a new Camera asset type with a required integer field called Lenses, without modifying the source code. |
| [4:00](https://youtu.be/V0bHgHWPV-g?t=240) – 4:12 | Sign back in as the capturer and display approved, rejected and pending submissions. |
| [4:12](https://youtu.be/V0bHgHWPV-g?t=252) – 4:46 | Demonstrate reminder emails and the approval history of a previously submitted UPS. |
| [4:46](https://youtu.be/V0bHgHWPV-g?t=286) – 5:07 | Refresh the local email inbox, display the monitor reminder and follow asset review links. |

## Functionality Demonstrated

- User authentication
- Capturer and Approver roles
- Asset capturing
- Dynamic asset-specific fields
- Vendor and purchase information
- Asset approval and rejection
- Rejection reasons
- Approved asset register
- Submission status tracking
- Approval and audit history
- Dynamic creation of asset types
- SMTP approval notification emails
- Automated approval reminder emails
- Direct asset review links

## Assets Featured

| Asset Tag | Asset Type | Make and Model | Approval Status |
| --- | --- | --- | --- |
| LAP-DEMO-02 | Laptop / Desktop | Dell Latitude | Approved |
| UPS DEM2 | UPS | APC P2422H | Rejected |
| MON01 | Monitor | Dell P2422H | Pending Approval |
| UPS DEMO1 | UPS | APC Smart-ups | Approved |
| Prin | Printer | HP S1500 | Approved |
| Phone demo | Mobile Phone | Samsung S22 | Approved |

## Sample Asset Data

### Laptop

| Field | Value |
| --- | --- |
| Asset Tag | LAP-DEMO-02 |
| Make | Dell |
| Model | Latitude |
| Serial Number | DELL-02 |
| Branch | Phoenix |
| Assigned User | Tester |
| Asset Status | In use |
| CPU | Intel Core i7 |
| RAM | 12 GB |
| Disk Type | SSD |
| Disk Capacity | 512 GB |
| Operating System | Windows 11 |
| Vendor | Demo IT Supplies |
| Price Excluding VAT | R 5,000.00 |
| Approval Status | Approved |

### UPS

| Field | Value |
| --- | --- |
| Asset Tag | UPS DEM2 |
| Make | APC |
| Model | P2422H |
| Serial Number | UP122 |
| Branch | Balito |
| Assigned User | Test Up |
| Asset Status | In stock |
| Battery Count | 2 |
| Vendor | Demo Power Systems |
| Price Excluding VAT | R 199.00 |
| Approval Status | Rejected |
| Rejection Reason | Defective |

## Dynamic Asset Type Creation

The demonstration shows how the approver can create a new asset type through the application interface.

| Configuration | Value |
| --- | --- |
| Asset Type | Camera |
| Custom Field | Lenses |
| Data Type | Integer |
| Required | Yes |

This demonstrates that new asset types and their associated fields can be configured without modifying the application's source code or creating a new database migration.

## Automated Reminder Demonstration

The application automatically sends reminder emails for assets that remain pending approval beyond the configured reminder threshold.

The video demonstrates reminder notifications for the monitor and an earlier UPS submission.

The approval history of `UPS DEMO1` contains evidence of the following events:

- Asset submitted
- Asset rejected
- Asset resubmitted
- Automated reminder sent

The recorded resubmission occurred at 21:23:33 SAST, followed by an automated reminder at 21:25:36 SAST, demonstrating a reminder interval of approximately two minutes.

The video displays the resulting emails and audit history rather than the configuration of the reminder threshold itself.

### Reminder Configuration

To reproduce the reminder demonstration, configure the following values in the `.env` file:

```dotenv
REMINDER_MINUTES=2
CHECK_SECONDS=5
LOCAL_MAIL=true
```

- `REMINDER_MINUTES`: Time before a pending asset triggers a reminder.
- `CHECK_SECONDS`: Frequency at which the application checks for overdue approvals.
- `LOCAL_MAIL`: Enables the local SMTP testing environment.

## Running the Demonstration Locally

### Step 1: Set Up the Application

Follow the installation and database setup instructions provided in the [README.md](README.md).

### Step 2: Start the Application

Run the following command using your configured Python virtual environment:

```powershell
python run_local.py
```

### Step 3: Open the Application

| Service | URL |
| --- | --- |
| AssetRegister | http://127.0.0.1:8000 |
| Local Email Inbox | http://127.0.0.1:8025 |

### Step 4: Demonstrate the Approval Workflow

1. Sign in as the capturer.
2. Capture a laptop and UPS.
3. Submit both assets for approval.
4. Sign out and sign in as the approver.
5. Approve the laptop.
6. Reject the UPS with a rejection reason.
7. View the approval history.
8. Create a new Camera asset type.

### Step 5: Demonstrate Automated Reminders

1. Sign in as the capturer.
2. Capture and submit a monitor for approval.
3. Leave the monitor pending approval for at least two minutes.
4. Open and refresh the local email inbox.
5. View the automated reminder email.
6. Follow the review link to the asset.
7. View the reminder event in the approval history.

### Step 6: Restore Default Settings

After completing the demonstration, restore the default reminder configuration:

```dotenv
REMINDER_MINUTES=120
CHECK_SECONDS=60
```

Restart the application to apply the changes.

## Conclusion

The demonstration showcases a functional IT Asset Register with role-based access, dynamic asset configuration, controlled approval workflows, audit history and automated email reminders.

The application uses Flask, PostgreSQL, Bootstrap, Alembic and pytest, and can be installed and run locally without Docker.
