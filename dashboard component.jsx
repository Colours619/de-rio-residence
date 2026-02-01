// components/Dashboard.jsx
import React, { useState, useEffect } from 'react';
import {
  Container,
  Grid,
  Paper,
  Typography,
  Card,
  CardContent,
  CardActions,
  Button,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  LinearProgress,
  Box
} from '@mui/material';
import {
  People,
  Bed,
  AttachMoney,
  Assignment,
  Warning,
  CheckCircle,
  TrendingUp
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { API_BASE_URL } from '../config';

const Dashboard = () => {
  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`${API_BASE_URL}/dashboard/`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setDashboardData(response.data);
    } catch (error) {
      console.error('Error fetching dashboard data:', error);
    } finally {
      setLoading(false);
    }
  };

  const StatCard = ({ title, value, icon, color, subtitle, onClick }) => (
    <Card 
      sx={{ 
        height: '100%',
        cursor: onClick ? 'pointer' : 'default',
        '&:hover': onClick ? { boxShadow: 6 } : {}
      }}
      onClick={onClick}
    >
      <CardContent>
        <Box display="flex" alignItems="center" mb={2}>
          <Box
            sx={{
              backgroundColor: `${color}20`,
              borderRadius: '50%',
              p: 1,
              mr: 2
            }}
          >
            {React.cloneElement(icon, { sx: { color } })}
          </Box>
          <Typography variant="h6" color="textSecondary">
            {title}
          </Typography>
        </Box>
        <Typography variant="h4" component="div" gutterBottom>
          {value}
        </Typography>
        {subtitle && (
          <Typography variant="body2" color="textSecondary">
            {subtitle}
          </Typography>
        )}
      </CardContent>
    </Card>
  );

  if (loading) {
    return <LinearProgress />;
  }

  return (
    <Container maxWidth="xl" sx={{ mt: 4, mb: 4 }}>
      <Typography variant="h4" gutterBottom>
        Front Desk Dashboard
      </Typography>

      {/* Statistics Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Total Residents"
            value={dashboardData?.total_residents || 0}
            icon={<People />}
            color="#1976d2"
            onClick={() => navigate('/residents')}
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Occupied Rooms"
            value={dashboardData?.occupied_rooms || 0}
            icon={<Bed />}
            color="#2e7d32"
            subtitle={`${dashboardData?.available_rooms || 0} available`}
            onClick={() => navigate('/rooms')}
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Monthly Revenue"
            value={`GHS ${dashboardData?.total_revenue?.toLocaleString() || 0}`}
            icon={<AttachMoney />}
            color="#ed6c02"
            subtitle={`${dashboardData?.pending_payments || 0} pending`}
            onClick={() => navigate('/payments')}
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Open Tickets"
            value={dashboardData?.open_tickets || 0}
            icon={<Warning />}
            color="#d32f2f"
            onClick={() => navigate('/maintenance')}
          />
        </Grid>
      </Grid>

      {/* Occupancy Chart */}
      <Grid container spacing={3}>
        <Grid item xs={12} md={8}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6" gutterBottom>
              Occupancy Rate
            </Typography>
            <Box display="flex" alignItems="center">
              <Box flexGrow={1} mr={2}>
                <LinearProgress 
                  variant="determinate" 
                  value={dashboardData?.occupancy_rate || 0}
                  sx={{ height: 20, borderRadius: 5 }}
                />
              </Box>
              <Typography variant="h6">
                {dashboardData?.occupancy_rate?.toFixed(1) || 0}%
              </Typography>
            </Box>
          </Paper>

          {/* Recent Residents */}
          <Paper sx={{ p: 2, mt: 3 }}>
            <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
              <Typography variant="h6">Recent Residents</Typography>
              <Button 
                variant="outlined" 
                size="small"
                onClick={() => navigate('/residents/new')}
              >
                New Resident
              </Button>
            </Box>
            <TableContainer>
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Name</TableCell>
                    <TableCell>Student ID</TableCell>
                    <TableCell>University</TableCell>
                    <TableCell>Room</TableCell>
                    <TableCell>Status</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {dashboardData?.recent_residents?.map((resident) => (
                    <TableRow 
                      key={resident.id}
                      hover
                      onClick={() => navigate(`/residents/${resident.id}`)}
                      sx={{ cursor: 'pointer' }}
                    >
                      <TableCell>{resident.full_name}</TableCell>
                      <TableCell>{resident.student_id}</TableCell>
                      <TableCell>{resident.university}</TableCell>
                      <TableCell>{resident.current_room?.room_number || 'N/A'}</TableCell>
                      <TableCell>
                        <Chip 
                          label={resident.is_active ? 'Active' : 'Inactive'}
                          size="small"
                          color={resident.is_active ? 'success' : 'default'}
                        />
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          </Paper>
        </Grid>

        {/* Quick Actions & Recent Activity */}
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 2, mb: 3 }}>
            <Typography variant="h6" gutterBottom>
              Quick Actions
            </Typography>
            <Grid container spacing={2}>
              <Grid item xs={12}>
                <Button
                  variant="contained"
                  fullWidth
                  startIcon={<People />}
                  onClick={() => navigate('/check-in')}
                >
                  Check-in Resident
                </Button>
              </Grid>
              <Grid item xs={12}>
                <Button
                  variant="outlined"
                  fullWidth
                  startIcon={<AttachMoney />}
                  onClick={() => navigate('/payments/new')}
                >
                  Record Payment
                </Button>
              </Grid>
              <Grid item xs={12}>
                <Button
                  variant="outlined"
                  fullWidth
                  startIcon={<Assignment />}
                  onClick={() => navigate('/maintenance/new')}
                >
                  Create Maintenance Ticket
                </Button>
              </Grid>
              <Grid item xs={12}>
                <Button
                  variant="outlined"
                  fullWidth
                  startIcon={<CheckCircle />}
                  onClick={() => navigate('/check-out')}
                >
                  Process Check-out
                </Button>
              </Grid>
            </Grid>
          </Paper>

          {/* Recent Payments */}
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6" gutterBottom>
              Recent Payments
            </Typography>
            {dashboardData?.recent_payments?.map((payment) => (
              <Box key={payment.id} mb={2} p={1} sx={{ borderBottom: '1px solid #eee' }}>
                <Box display="flex" justifyContent="space-between">
                  <Typography variant="body2">
                    {payment.resident_name}
                  </Typography>
                  <Typography variant="body2" fontWeight="bold">
                    {payment.formatted_amount}
                  </Typography>
                </Box>
                <Box display="flex" justifyContent="space-between" mt={0.5}>
                  <Typography variant="caption" color="textSecondary">
                    Room {payment.room_number}
                  </Typography>
                  <Chip
                    label={payment.status}
                    size="small"
                    color={payment.status === 'COMPLETED' ? 'success' : 'warning'}
                  />
                </Box>
              </Box>
            ))}
          </Paper>
        </Grid>
      </Grid>
    </Container>
  );
};

export default Dashboard;