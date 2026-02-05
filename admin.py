"""Streamlit Admin Dashboard for NTAG 424 DNA Visit Logging System"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker

from config import settings
from database import Worker, WorkerPhone, Client, NFCTag, Visit

# Page configuration
st.set_page_config(
    page_title="Home Care Admin Dashboard",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Database connection
@st.cache_resource
def get_engine():
    return create_engine(settings.database_url, echo=False)

engine = get_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    return SessionLocal()

# Sidebar navigation
st.sidebar.title("🏠 Admin Dashboard")
page = st.sidebar.radio(
    "Navigation",
    ["📊 Dashboard", "👷 Workers", "👥 Clients", "🏷️ NFC Tags", "📋 Visit Logs"]
)

# ============================================================================
# DASHBOARD PAGE
# ============================================================================
if page == "📊 Dashboard":
    st.title("📊 Dashboard Overview")
    
    db = get_db()
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    total_workers = db.query(Worker).count()
    total_clients = db.query(Client).count()
    total_tags = db.query(NFCTag).filter(NFCTag.is_active == True).count()
    today_visits = db.query(Visit).filter(
        Visit.visited_at >= datetime.now().date()
    ).count()
    
    col1.metric("Total Workers", total_workers)
    col2.metric("Total Clients", total_clients)
    col3.metric("Active NFC Tags", total_tags)
    col4.metric("Today's Visits", today_visits)
    
    # Recent visits
    st.subheader("Recent Clock-ins")
    
    recent_visits = db.query(Visit).order_by(Visit.visited_at.desc()).limit(10).all()
    
    if recent_visits:
        visit_data = []
        for v in recent_visits:
            visit_data.append({
                "Time": v.visited_at.strftime("%Y-%m-%d %H:%M"),
                "Worker": v.worker.name if v.worker else "Unknown",
                "Phone": v.phone_number,
                "Client": v.client.name,
                "Verified": "✓" if v.cmac_verified else "✗"
            })
        
        df = pd.DataFrame(visit_data)
        st.dataframe(df, use_container_width=True)
    else:
        st.info("No visits recorded yet")
    
    # Visit trends (last 7 days)
    st.subheader("Visit Trends (Last 7 Days)")
    
    seven_days_ago = datetime.now() - timedelta(days=7)
    visits_7days = db.query(
        func.date(Visit.visited_at).label('date'),
        func.count(Visit.id).label('count')
    ).filter(
        Visit.visited_at >= seven_days_ago
    ).group_by(
        func.date(Visit.visited_at)
    ).all()
    
    if visits_7days:
        trend_df = pd.DataFrame([
            {"Date": str(v.date), "Visits": v.count}
            for v in visits_7days
        ])
        fig = px.bar(trend_df, x="Date", y="Visits", title="Daily Visits")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No visit data for the last 7 days")
    
    db.close()

# ============================================================================
# WORKERS PAGE
# ============================================================================
elif page == "👷 Workers":
    st.title("👷 Worker Management")
    
    db = get_db()
    
    # Add new worker
    with st.expander("➕ Add New Worker"):
        with st.form("add_worker"):
            worker_name = st.text_input("Worker Name*")
            phone_numbers = st.text_area(
                "Phone Numbers (one per line)*",
                help="Enter one or more Australian mobile numbers"
            )
            primary_phone_idx = st.number_input(
                "Primary Phone (line number)",
                min_value=1,
                value=1,
                help="Which phone number should be primary? (1 = first line)"
            )
            
            if st.form_submit_button("Add Worker"):
                if worker_name and phone_numbers:
                    phones = [p.strip() for p in phone_numbers.split('\n') if p.strip()]
                    
                    if phones:
                        # Create worker
                        new_worker = Worker(name=worker_name)
                        db.add(new_worker)
                        db.flush()
                        
                        # Add phone numbers
                        for idx, phone in enumerate(phones, 1):
                            is_primary = (idx == primary_phone_idx)
                            worker_phone = WorkerPhone(
                                worker_id=new_worker.id,
                                phone_number=phone,
                                is_primary=is_primary
                            )
                            db.add(worker_phone)
                        
                        db.commit()
                        st.success(f"Worker '{worker_name}' added successfully!")
                        st.rerun()
                    else:
                        st.error("Please enter at least one phone number")
                else:
                    st.error("Please fill all required fields")
    
    # List workers
    st.subheader("Current Workers")
    
    # Search box
    search_term = st.text_input(
        "🔍 Search by name or phone number",
        placeholder="Enter worker name or phone number...",
        help="Search will filter workers in real-time",
        key="worker_search"
    )
    
    # Get all workers
    workers = db.query(Worker).all()
    
    # Filter workers based on search term
    if search_term:
        search_lower = search_term.lower()
        filtered_workers = []
        for w in workers:
            # Check if name matches
            if search_lower in w.name.lower():
                filtered_workers.append(w)
                continue
            # Check if any phone number matches
            if any(search_lower in phone.phone_number.lower() for phone in w.phones):
                filtered_workers.append(w)
        
        if filtered_workers:
            st.caption(f"Found {len(filtered_workers)} worker(s) matching '{search_term}'")
        else:
            st.warning(f"No workers found matching '{search_term}'")
        
        workers = filtered_workers
    else:
        st.caption(f"Showing all {len(workers)} worker(s)")
    
    # Initialize session state for editing
    if 'editing_worker_id' not in st.session_state:
        st.session_state.editing_worker_id = None
    
    if workers:
        for worker in workers:
            with st.container():
                # Check if this worker is being edited
                if st.session_state.editing_worker_id == worker.id:
                    # Show edit form
                    with st.form(f"edit_worker_{worker.id}"):
                        st.write(f"**Editing: {worker.name}**")
                        
                        # Edit worker name
                        edit_name = st.text_input("Worker Name*", value=worker.name)
                        
                        # Edit phone numbers
                        st.write("**Phone Numbers:**")
                        
                        # Display existing phones with delete option
                        phones_to_delete = []
                        new_primary_phone_id = None
                        
                        for idx, phone in enumerate(worker.phones):
                            col_phone, col_primary, col_del = st.columns([3, 1, 1])
                            with col_phone:
                                st.text_input(f"Phone {idx+1}", value=phone.phone_number, disabled=True, key=f"phone_{worker.id}_{phone.id}")
                            with col_primary:
                                is_primary = st.checkbox("Primary", value=phone.is_primary, key=f"primary_{worker.id}_{phone.id}")
                                if is_primary and not phone.is_primary:
                                    new_primary_phone_id = phone.id
                            with col_del:
                                if st.checkbox("Delete", key=f"del_phone_{worker.id}_{phone.id}"):
                                    phones_to_delete.append(phone.id)
                        
                        # Add new phone numbers
                        st.write("**Add New Phone Numbers:**")
                        new_phones = st.text_area(
                            "New phones (one per line)",
                            help="Enter new phone numbers to add",
                            key=f"new_phones_{worker.id}"
                        )
                        
                        col_save, col_cancel = st.columns(2)
                        with col_save:
                            if st.form_submit_button("💾 Save Changes"):
                                if edit_name:
                                    # Update worker name
                                    worker.name = edit_name
                                    
                                    # Delete marked phones (only if not the last one)
                                    if phones_to_delete:
                                        remaining_phones = [p for p in worker.phones if p.id not in phones_to_delete]
                                        if len(remaining_phones) == 0 and not new_phones.strip():
                                            st.error("❌ Cannot delete all phone numbers! Worker must have at least one phone number.")
                                            st.stop()
                                        
                                        for phone_id in phones_to_delete:
                                            phone_to_del = db.query(WorkerPhone).filter(WorkerPhone.id == phone_id).first()
                                            if phone_to_del:
                                                db.delete(phone_to_del)
                                    
                                    # Update primary phone
                                    if new_primary_phone_id:
                                        # Set all to non-primary first
                                        for phone in worker.phones:
                                            phone.is_primary = False
                                        # Set new primary
                                        for phone in worker.phones:
                                            if phone.id == new_primary_phone_id:
                                                phone.is_primary = True
                                    
                                    # Add new phones
                                    if new_phones.strip():
                                        new_phone_list = [p.strip() for p in new_phones.split('\n') if p.strip()]
                                        for idx, phone_num in enumerate(new_phone_list):
                                            # Check if phone already exists
                                            existing = db.query(WorkerPhone).filter(WorkerPhone.phone_number == phone_num).first()
                                            if existing:
                                                st.warning(f"⚠️ Phone {phone_num} already exists, skipping")
                                                continue
                                            
                                            new_phone = WorkerPhone(
                                                worker_id=worker.id,
                                                phone_number=phone_num,
                                                is_primary=(idx == 0 and len(worker.phones) == len(phones_to_delete))
                                            )
                                            db.add(new_phone)
                                    
                                    try:
                                        db.commit()
                                        st.success(f"✅ Worker '{edit_name}' updated successfully!")
                                        st.session_state.editing_worker_id = None
                                        st.rerun()
                                    except Exception as e:
                                        db.rollback()
                                        st.error(f"❌ Error: {str(e)}")
                                else:
                                    st.error("Please fill worker name")
                        
                        with col_cancel:
                            if st.form_submit_button("❌ Cancel"):
                                st.session_state.editing_worker_id = None
                                st.rerun()
                else:
                    # Show normal view
                    col1, col2 = st.columns([3, 1])
                    
                    with col1:
                        st.write(f"**{worker.name}**")
                        phones_list = [
                            f"{p.phone_number} {'(Primary)' if p.is_primary else ''}"
                            for p in worker.phones
                        ]
                        st.write("📞 " + ", ".join(phones_list))
                    
                    with col2:
                        col_edit, col_delete = st.columns(2)
                        with col_edit:
                            if st.button("✏️", key=f"edit_worker_{worker.id}", help="Edit"):
                                st.session_state.editing_worker_id = worker.id
                                st.rerun()
                        with col_delete:
                            if st.button("🗑️", key=f"del_worker_{worker.id}", help="Delete"):
                                db.delete(worker)
                                db.commit()
                                st.success(f"Deleted worker '{worker.name}'")
                                st.rerun()
                
                st.divider()
    else:
        st.info("No workers registered yet")
    
    db.close()

# ============================================================================
# CLIENTS PAGE
# ============================================================================
elif page == "👥 Clients":
    st.title("👥 Client Management")
    
    db = get_db()
    
    # Add new client
    with st.expander("➕ Add New Client"):
        with st.form("add_client"):
            col1, col2 = st.columns(2)
            
            with col1:
                client_id = st.text_input("Client ID*", help="Unique identifier")
                client_name = st.text_input("Client Name*")
                contact_phone = st.text_input("Contact Phone")
            
            with col2:
                address = st.text_area("Address")
                latitude = st.number_input("Latitude", format="%.6f", value=-33.8688)
                longitude = st.number_input("Longitude", format="%.6f", value=151.2093)
            
            if st.form_submit_button("Add Client"):
                if client_id and client_name:
                    # Check if client_id already exists
                    existing_client = db.query(Client).filter(Client.client_id == client_id).first()
                    if existing_client:
                        st.error(f"❌ Client ID '{client_id}' already exists! Please use a different ID.")
                        st.info(f"Existing client with this ID: {existing_client.name}")
                    else:
                        new_client = Client(
                            client_id=client_id,
                            name=client_name,
                            address=address,
                            contact_phone=contact_phone,
                            latitude=latitude,
                            longitude=longitude
                        )
                        db.add(new_client)
                        try:
                            db.commit()
                            st.success(f"✅ Client '{client_name}' added successfully!")
                            st.rerun()
                        except Exception as e:
                            db.rollback()
                            st.error(f"❌ Database error: {str(e)}")
                else:
                    st.error("Please fill all required fields")
    
    # Search and filter
    st.subheader("Current Clients")
    
    # Search box
    search_term = st.text_input(
        "🔍 Search by name or phone number",
        placeholder="Enter client name or phone number...",
        help="Search will filter clients in real-time"
    )
    
    # Get all clients
    clients = db.query(Client).all()
    
    # Filter clients based on search term
    if search_term:
        search_lower = search_term.lower()
        filtered_clients = [
            c for c in clients 
            if (search_lower in c.name.lower()) or 
               (c.contact_phone and search_lower in c.contact_phone.lower())
        ]
        
        if filtered_clients:
            st.caption(f"Found {len(filtered_clients)} client(s) matching '{search_term}'")
        else:
            st.warning(f"No clients found matching '{search_term}'")
        
        clients = filtered_clients
    else:
        st.caption(f"Showing all {len(clients)} client(s)")
    
    # List clients
    
    # Initialize session state for editing
    if 'editing_client_id' not in st.session_state:
        st.session_state.editing_client_id = None
    
    if clients:
        for client in clients:
            with st.container():
                # Check if this client is being edited
                if st.session_state.editing_client_id == client.id:
                    # Show edit form
                    with st.form(f"edit_client_{client.id}"):
                        st.write(f"**Editing: {client.name}**")
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            edit_client_id = st.text_input("Client ID*", value=client.client_id)
                            edit_name = st.text_input("Client Name*", value=client.name)
                            edit_phone = st.text_input("Contact Phone", value=client.contact_phone or "")
                        
                        with col2:
                            edit_address = st.text_area("Address", value=client.address or "")
                            edit_lat = st.number_input("Latitude", format="%.6f", value=float(client.latitude) if client.latitude else -33.8688)
                            edit_lng = st.number_input("Longitude", format="%.6f", value=float(client.longitude) if client.longitude else 151.2093)
                        
                        col_save, col_cancel = st.columns(2)
                        with col_save:
                            if st.form_submit_button("💾 Save Changes"):
                                if edit_client_id and edit_name:
                                    # Check if client_id changed and if new one already exists
                                    if edit_client_id != client.client_id:
                                        existing = db.query(Client).filter(Client.client_id == edit_client_id).first()
                                        if existing:
                                            st.error(f"❌ Client ID '{edit_client_id}' already exists!")
                                            st.stop()
                                    
                                    # Update client
                                    client.client_id = edit_client_id
                                    client.name = edit_name
                                    client.address = edit_address
                                    client.contact_phone = edit_phone or None
                                    client.latitude = edit_lat
                                    client.longitude = edit_lng
                                    
                                    try:
                                        db.commit()
                                        st.success(f"✅ Client '{edit_name}' updated successfully!")
                                        st.session_state.editing_client_id = None
                                        st.rerun()
                                    except Exception as e:
                                        db.rollback()
                                        st.error(f"❌ Error: {str(e)}")
                                else:
                                    st.error("Please fill all required fields")
                        
                        with col_cancel:
                            if st.form_submit_button("❌ Cancel"):
                                st.session_state.editing_client_id = None
                                st.rerun()
                else:
                    # Show normal view
                    col1, col2 = st.columns([3, 1])
                    
                    with col1:
                        st.write(f"**{client.name}** (ID: {client.client_id})")
                        if client.address:
                            st.write(f"📍 {client.address}")
                        if client.contact_phone:
                            st.write(f"📞 {client.contact_phone}")
                    
                    with col2:
                        col_edit, col_delete = st.columns(2)
                        with col_edit:
                            if st.button("✏️", key=f"edit_client_{client.id}", help="Edit"):
                                st.session_state.editing_client_id = client.id
                                st.rerun()
                        with col_delete:
                            if st.button("🗑️", key=f"del_client_{client.id}", help="Delete"):
                                db.delete(client)
                                db.commit()
                                st.success(f"Deleted client '{client.name}'")
                                st.rerun()
                
                st.divider()
    else:
        st.info("No clients registered yet")
    
    db.close()

# ============================================================================
# NFC TAGS PAGE
# ============================================================================
elif page == "🏷️ NFC Tags":
    st.title("🏷️ NFC Tag Management")
    
    db = get_db()
    
    # Add new tag
    with st.expander("➕ Register New NTAG 424 DNA Tag"):
        with st.form("add_tag"):
            tag_uid = st.text_input(
                "Tag UID (Hex)*",
                help="7-byte UID in hexadecimal (e.g., 04E1F2A3B4C5D6)"
            )
            
            clients = db.query(Client).all()
            client_options = {f"{c.name} ({c.client_id})": c.id for c in clients}
            selected_client = st.selectbox("Assign to Client*", options=list(client_options.keys()))
            
            aes_key = st.text_input(
                "AES Key (Hex)*",
                help="32 hex characters (16 bytes)",
                type="password"
            )
            
            is_active = st.checkbox("Active", value=True)
            
            if st.form_submit_button("Register Tag"):
                if tag_uid and selected_client and aes_key:
                    client_id = client_options[selected_client]
                    
                    new_tag = NFCTag(
                        tag_uid=tag_uid.upper(),
                        client_id=client_id,
                        aes_key=aes_key,
                        is_active=is_active
                    )
                    db.add(new_tag)
                    try:
                        db.commit()
                        st.success("NFC tag registered successfully!")
                        st.rerun()
                    except Exception as e:
                        db.rollback()
                        st.error(f"Error: {str(e)}")
                else:
                    st.error("Please fill all required fields")
    
    # List tags
    st.subheader("Registered NFC Tags")
    
    tags = db.query(NFCTag).all()
    
    if tags:
        for tag in tags:
            with st.container():
                col1, col2, col3 = st.columns([2, 2, 1])
                
                with col1:
                    status = "🟢 Active" if tag.is_active else "🔴 Inactive"
                    st.write(f"**Tag UID:** {tag.tag_uid}")
                    st.write(f"**Status:** {status}")
                
                with col2:
                    st.write(f"**Client:** {tag.client.name}")
                    st.write(f"**Client ID:** {tag.client.client_id}")
                
                with col3:
                    if tag.is_active:
                        if st.button("Deactivate", key=f"deact_tag_{tag.id}"):
                            tag.is_active = False
                            db.commit()
                            st.rerun()
                    else:
                        if st.button("Activate", key=f"act_tag_{tag.id}"):
                            tag.is_active = True
                            db.commit()
                            st.rerun()
                    
                    if st.button("🗑️", key=f"del_tag_{tag.id}"):
                        db.delete(tag)
                        db.commit()
                        st.rerun()
                
                st.divider()
    else:
        st.info("No NFC tags registered yet")
    
    db.close()

# ============================================================================
# VISIT LOGS PAGE
# ============================================================================
elif page == "📋 Visit Logs":
    st.title("📋 Visit Logs")
    
    db = get_db()
    
    # Filters
    st.subheader("Filters")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        workers = db.query(Worker).all()
        worker_filter = st.selectbox(
            "Filter by Worker",
            options=["All"] + [w.name for w in workers]
        )
    
    with col2:
        clients = db.query(Client).all()
        client_filter = st.selectbox(
            "Filter by Client",
            options=["All"] + [c.name for c in clients]
        )
    
    with col3:
        date_range = st.date_input(
            "Date Range",
            value=(datetime.now() - timedelta(days=7), datetime.now())
        )
    
    # Build query
    query = db.query(Visit)
    
    if worker_filter != "All":
        selected_worker = next(w for w in workers if w.name == worker_filter)
        query = query.filter(Visit.worker_id == selected_worker.id)
    
    if client_filter != "All":
        selected_client = next(c for c in clients if c.name == client_filter)
        query = query.filter(Visit.client_id == selected_client.id)
    
    if len(date_range) == 2:
        start_date, end_date = date_range
        query = query.filter(
            Visit.visited_at >= datetime.combine(start_date, datetime.min.time()),
            Visit.visited_at <= datetime.combine(end_date, datetime.max.time())
        )
    
    visits = query.order_by(Visit.visited_at.desc()).all()
    
    # Display results
    st.subheader(f"Results ({len(visits)} visits)")
    
    if visits:
        visit_data = []
        for v in visits:
            visit_data.append({
                "Date": v.visited_at.strftime("%Y-%m-%d"),
                "Time": v.visited_at.strftime("%H:%M:%S"),
                "Worker": v.worker.name if v.worker else "Unknown",
                "Phone": v.phone_number,
                "Client": v.client.name,
                "Latitude": f"{float(v.latitude):.6f}",
                "Longitude": f"{float(v.longitude):.6f}",
                "Verified": "✓" if v.cmac_verified else "✗"
            })
        
        df = pd.DataFrame(visit_data)
        st.dataframe(df, use_container_width=True)
        
        # Download CSV
        csv = df.to_csv(index=False)
        st.download_button(
            label="📥 Download CSV",
            data=csv,
            file_name=f"visit_logs_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )
        
        # Charts
        st.subheader("Analytics")
        
        # Visits by worker
        col1, col2 = st.columns(2)
        
        with col1:
            worker_counts = df.groupby("Worker").size().reset_index(name="Visits")
            fig = px.pie(worker_counts, values="Visits", names="Worker", title="Visits by Worker")
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            client_counts = df.groupby("Client").size().reset_index(name="Visits")
            fig = px.bar(client_counts, x="Client", y="Visits", title="Visits by Client")
            st.plotly_chart(fig, use_container_width=True)
    
    else:
        st.info("No visits found matching the filters")
    
    db.close()

# Footer
st.sidebar.markdown("---")
st.sidebar.caption("NTAG 424 DNA Visit Logging System v1.0")
